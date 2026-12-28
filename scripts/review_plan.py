"""Build a code review plan: which files to review, their change status, rule pages and groups.

Usage:
  python review_plan.py --repo PATH [--mode workspace|range|commit|tree] [--from REF] [--to REF]
                        [--commit REF] [--exclude GLOB]... [--include-tests | --skip-tests] [--group-size N]
                        [--out FILE]

The plan is JSON. Each reviewable file lists the rule pages from assets/rule-map.json; each left-out file
has a reason from assets/review-exclusions.json. Secret paths are never opened. A change's own test files
are reviewed unless --skip-tests leaves them out; tree mode leaves tests out unless --include-tests. Outside
tree mode each file lists its changed lines as blocks, and the report explains every block.

Runs only read-only Git operations with optional locks and
fsmonitor turned off, starts them without a console window, uses no network, and writes only --out or
standard output. --out may not point inside the reviewed folder.
Exit status: 0 plan written, 1 a Git command failed, 2 bad arguments or unreadable input.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from functools import lru_cache
from pathlib import Path, PurePosixPath

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))
import review_evidence as evidence
import review_history as history
import review_impact
import review_risk as risk
import api_contracts
RULE_MAP = SKILL / "assets" / "rule-map.json"
EXCLUSIONS = SKILL / "assets" / "review-exclusions.json"
READ_ONLY_GIT = {"rev-parse", "ls-files", "ls-tree", "diff", "merge-base", "show", "grep", "blame", "rev-list"}
PATCH = ["diff", "--no-ext-diff", "--no-textconv", "--no-color", "--no-renames"]
# A literal new-side file can also match an old directory. With renames off,
# all descendants of that old directory are deletions, never part of this patch.
REVIEW_PATCH = ["--literal-pathspecs", *PATCH, "--diff-filter=d", "--submodule=short"]
STATUS = {"A": "added", "M": "modified", "D": "deleted", "R": "renamed", "C": "copied", "T": "type-changed",
          "U": "unmerged", "X": "unknown"}
PROBE = "\x00probe"


class GitError(RuntimeError):
    """A Git command failed; the message holds the command and its error output."""


def expand_braces(pattern: str) -> list[str]:
    """Expand {a,b} alternatives, including nested ones; an unbalanced brace stays literal."""
    start = pattern.find("{")
    if start < 0:
        return [pattern]
    depth, end = 0, -1
    for index in range(start, len(pattern)):
        if pattern[index] == "{":
            depth += 1
        elif pattern[index] == "}":
            depth -= 1
            if depth == 0:
                end = index
                break
    if end < 0:
        return [pattern]
    parts, depth, current = [], 0, ""
    for char in pattern[start + 1:end]:
        if char == "," and depth == 0:
            parts.append(current)
            current = ""
            continue
        depth += char == "{"
        depth -= char == "}"
        current += char
    parts.append(current)
    return [expanded for part in parts for expanded in expand_braces(pattern[:start] + part + pattern[end + 1:])]


@lru_cache(maxsize=None)
def glob_regex(pattern: str) -> re.Pattern[str]:
    """Translate one brace-free glob: ** crosses folders, * and ? stay within one name."""
    out, index = [], 0
    while index < len(pattern):
        if pattern.startswith("**/", index):
            out.append("(?:[^/]*/)*")
            index += 3
        elif pattern.startswith("/**", index) and index + 3 == len(pattern):
            out.append("(?:/.*)?")
            index += 3
        elif pattern.startswith("**", index):
            out.append(".*")
            index += 2
        elif pattern[index] == "*":
            out.append("[^/]*")
            index += 1
        elif pattern[index] == "?":
            out.append("[^/]")
            index += 1
        else:
            out.append(re.escape(pattern[index]))
            index += 1
    return re.compile("".join(out), re.IGNORECASE | re.DOTALL)


def glob_match(pattern: str, path: str) -> bool:
    return any(glob_regex(part).fullmatch(path) for part in expand_braces(pattern))


def any_match(patterns: list[str], path: str) -> bool:
    return any(glob_match(pattern, path) for pattern in patterns)


def normalize(path: str) -> str:
    text = path.replace("\\", "/")
    while text.startswith("./"):
        text = text[2:]
    return text


def is_secret(path: str, exclusions: dict) -> bool:
    secret = exclusions["secret_paths"]
    name = PurePosixPath(path).name.lower()
    if name not in {example.lower() for example in secret["env_file_examples"]}:
        if name in {item.lower() for item in secret["env_file_names"]}:
            return True
        if any(name.startswith(prefix.lower()) for prefix in secret["env_file_prefixes"]):
            return True
    return any_match(secret["patterns"], path)


def first_line(text: str) -> str:
    for line in text.splitlines():
        if line.strip():
            return line.strip()
    return ""


def rule_pages(path: str, rule_map: dict, read_head) -> list[str] | None:
    """Return the first matching rule's pages, or None when only the default applies."""
    for rule in rule_map["rules"]:
        if not any_match(rule["patterns"], path):
            continue
        prefixes = rule.get("first_line_prefixes")
        if prefixes and not first_line(read_head(path)).startswith(tuple(prefixes)):
            continue
        return list(rule["pages"])
    return None


def classify(path: str, status: str, config: dict, options) -> tuple[str, object]:
    """Return ("review", pages) or ("excluded", reason) for one path."""
    exclusions, rule_map = config["exclusions"], config["rule_map"]
    if is_secret(path, exclusions):
        return "excluded", "secret path; never opened"
    for group in exclusions["excluded"]:
        if group.get("include_flag") == "--include-tests" and options.include_tests:
            continue
        if any_match(group["patterns"], path):
            return "excluded", group["reason"]
    if any_match(options.exclude, path):
        return "excluded", "excluded by --exclude"
    if status == "deleted":
        return "excluded", "deleted; the old side is context only"
    pages = rule_pages(path, rule_map, options.read_head)
    if pages is None:
        suffix = PurePosixPath(path).suffix.lower()
        if suffix not in {item.lower() for item in exclusions["reviewable_extensions"]}:
            return "excluded", "not a reviewable file type"
        pages = list(rule_map["default"])
    return "review", pages


def git(repo: Path, *args: str, stdin=b"") -> bytes:
    if args[0] not in READ_ONLY_GIT and args not in {
        ("hash-object", "-t", "tree", "--stdin"), ("config", "--null", "--name-only", "--list"),
        ("check-attr", "-z", "--stdin", "filter"), ("config", "--bool", "--get", "core.filemode")
    } and not (len(args) == 3 and args[0] == "cat-file" and args[1] in {"commit", "-s", "blob"}):
        raise ValueError(f"refusing a Git command that is not on the read-only list: {args[0]}")
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0", GIT_PAGER="cat", LC_ALL="C",
               GIT_NO_LAZY_FETCH="1")
    for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR", "GIT_OBJECT_DIRECTORY",
                "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_QUARANTINE_PATH", "GIT_NAMESPACE",
                "GIT_PREFIX", "GIT_SHALLOW_FILE", "GIT_GRAFT_FILE"):
        env.pop(key, None)
    command = ["git", "--no-pager", "-c", "core.quotepath=off", "-c", "core.fsmonitor=false", "-C", str(repo), *args]
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        done = subprocess.run(command, input=stdin, capture_output=True, env=env, creationflags=flags, timeout=300, check=False)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise GitError(f"git {' '.join(args)}: {error}") from error
    if done.returncode != 0 and not (args[0] == "grep" and done.returncode == 1 and not done.stderr):
        raise GitError(f"git {' '.join(args)}: {done.stderr.decode('utf-8', 'replace').strip()}")
    return done.stdout


def parse_name_status(data: bytes) -> list[dict]:
    """Parse `--name-status -z` output into path records; renames and copies carry old_path."""
    fields = [item.decode("utf-8", "surrogateescape") for item in data.split(b"\0") if item]
    records, index = [], 0
    while index < len(fields):
        code = fields[index]
        letter = code[:1]
        if letter in {"R", "C"}:
            records.append({"path": fields[index + 2], "status": STATUS[letter],
                            "old_path": fields[index + 1]})
            index += 3
        else:
            records.append({"path": fields[index + 1], "status": STATUS.get(letter, "unknown")})
            index += 2
    return records


def parse_paths(data: bytes, status: str) -> list[dict]:
    return [{"path": item.decode("utf-8", "surrogateescape"), "status": status}
            for item in data.split(b"\0") if item]


def walk_folder(root: Path, config: dict, options) -> list[dict]:
    """List files under a folder that is not a Git repository, pruning excluded and secret folders."""
    records = []
    for current, folders, files in os.walk(root, followlinks=False):
        relative = Path(current).relative_to(root).as_posix()
        relative = "" if relative == "." else relative
        kept = []
        for folder in sorted(folders):
            probe = f"{relative}/{folder}/{PROBE}" if relative else f"{folder}/{PROBE}"
            if folder == ".git" or classify(probe, "existing", config, options)[1] != "not a reviewable file type":
                continue
            kept.append(folder)
        folders[:] = kept
        for name in sorted(files):
            records.append({"path": f"{relative}/{name}" if relative else name, "status": "existing"})
    return records


BLOCK_GAP = 10


def blocks(changed: list, removed: list) -> list[str]:
    """A file's changed lines as review blocks, each "start-end": spans at most BLOCK_GAP lines apart join one
    block. A change that only removes lines gets blocks from the removed lines of the old file, "old:start-end".
    The report gives every block a note on its behavior and on what was traced, so no changed code goes
    unexplained."""
    spans, prefix = (changed, "") if changed else (removed or [], "old:")
    merged: list[list[int]] = []
    for start, end in sorted(spans):
        if merged and start - merged[-1][1] <= BLOCK_GAP:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return [f"{prefix}{start}-{end}" for start, end in merged]


def group_files(paths: list[str], size: int) -> list[list[str]]:
    by_folder: dict[str, list[str]] = {}
    for path in sorted(paths):
        by_folder.setdefault(str(PurePosixPath(path).parent), []).append(path)
    groups = []
    for folder in sorted(by_folder):
        members = by_folder[folder]
        groups.extend(members[start:start + size] for start in range(0, len(members), size))
    return groups


HUNK = re.compile(rb"^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@")


def hunk_delta(patch: bytes, old: list, new: list):
    """Changes and new-side spans from a zero-context patch, or None when any line disagrees with old or new."""
    changes, spans, old_no, new_no, in_hunk = [], [], 0, 0, False
    for raw in patch.split(b"\n"):
        match = HUNK.match(raw)
        if match:
            old_no, new_no, in_hunk = int(match.group(1)), int(match.group(2)), True
            if old_no == 0:
                old_no = 1
            if new_no == 0:
                new_no = 1
            continue
        if not in_hunk or not raw or raw.startswith(b"\\"):
            continue
        text = raw[1:].decode("utf-8", "replace").rstrip("\r")
        if raw[:1] == b"-":
            if old_no > len(old) or old[old_no - 1].rstrip("\r") != text:
                return None
            changes.append(("old", old_no, old[old_no - 1]))
            old_no += 1
        elif raw[:1] == b"+":
            if new_no > len(new) or new[new_no - 1].rstrip("\r") != text:
                return None
            changes.append(("new", new_no, new[new_no - 1]))
            if spans and spans[-1][1] == new_no - 1:
                spans[-1][1] = new_no
            else:
                spans.append([new_no, new_no])
            new_no += 1
    added = {number for side, number, _ in changes if side == "new"}
    removed = {number for side, number, _ in changes if side == "old"}
    # The patch is complete only if what it leaves untouched is the same text on both sides.
    if [line for i, line in enumerate(new, 1) if i not in added] != \
            [line for i, line in enumerate(old, 1) if i not in removed]:
        return None
    return changes, spans


def git_delta(repo, base, snapshot, record, old, new):
    """Fall back to Git's own zero-context diff of the same two versions when the line comparison is capped."""
    old_path = record.get("old_path", record["path"])
    if snapshot:
        args = [*PATCH, "--text", "-U0", f"{base}:{old_path}", f"{snapshot}:{record['path']}"]
    elif old_path == record["path"]:
        args = [*PATCH, "--text", "-U0", base, "--", record["path"]]
    else:
        return None
    try:
        return hunk_delta(git(repo, *args), old, new)
    except (GitError, ValueError):
        return None


def empty_tree(repo):
    return git(repo, "hash-object", "-t", "tree", "--stdin").decode().strip()


def workspace_changes(repo, base, config, options, metadata=None):
    indexed = evidence.index_entries(repo, git, metadata)
    keys = git(repo, "config", "--null", "--name-only", "--list").split(b"\0")
    filemode = (b"core.filemode" not in keys or
                git(repo, "config", "--bool", "--get", "core.filemode").strip() == b"true")
    if metadata is not None:
        metadata["filemode"] = filemode
    drivers = {key[7:key.rindex(b".")] for key in keys
               if key.startswith(b"filter.") and key.endswith((b".clean", b".process"))}
    if drivers:
        tracked = b"".join(path.encode("utf-8", "surrogateescape") + b"\0" for path in indexed)
        attrs = git(repo, "check-attr", "-z", "--stdin", "filter", stdin=tracked).split(b"\0")
        if drivers.intersection(attrs[2::3]):
            raise GitError("workspace comparison refused: configured Git conversion filter on tracked files")
    # Compare HEAD object IDs with bytes from validated descriptors. Even a
    # name-only Git worktree diff can reopen a path after validation.
    original = {}
    for entry in git(repo, "ls-tree", "-rz", "--full-tree", base).split(b"\0"):
        if entry:
            header, name = entry.split(b"\t", 1)
            mode, _, oid = header.decode("ascii").split()
            original[name.decode("utf-8", "surrogateescape")] = (mode, oid)
    records = []
    for path in sorted(indexed.keys() | original.keys()):
        if protected_path(path, config["exclusions"]):
            continue
        owner_excluded = any_match(options.exclude, path)
        if path not in indexed:
            deleted = {"path": path, "status": "deleted"}
            if owner_excluded:
                deleted["reason"] = "excluded by --exclude"
            records.append(deleted)
            continue
        tag, index_mode = indexed[path]
        try:
            # During collection read_head is a no-op. Check presence separately
            # so excluded paths can still report a genuine deletion.
            (repo / path).lstat()
            if owner_excluded:
                records.append({"path": path, "status": "tracked", "reason": "excluded by --exclude"})
                continue
            verdict, reason = classify(path, "tracked", config, options)
            if verdict == "excluded":
                records.append({"path": path, "status": "tracked", "reason": reason})
                continue
            with evidence.verified_local_file(repo / path) as (handle, info):
                mode, oid = original.get(path, (None, base))
                local_mode = evidence.executable_mode(info)
                current_mode = local_mode if filemode else index_mode or mode
                staged_change = index_mode is not None and index_mode != mode
                record = {"path": path, "index_mode": index_mode}
                if filemode:
                    record["worktree_mode"] = local_mode
                if mode and (current_mode != mode or staged_change):
                    record.update(old_mode=mode, new_mode=current_mode)
                # Bound the read even if the file grows after fstat.
                data = None if info.st_size > evidence.LIMIT else handle.read(evidence.LIMIT + 1)
                record["status"] = "added" if not mode else "modified" if mode.startswith("100") else "type-changed"
                if data is None or len(data) > evidence.LIMIT:
                    if record["status"] == "modified" and "old_mode" not in record:
                        record["status"] = "tracked"
                    record["reason"] = f"exceeds {evidence.LIMIT} bytes; content not compared"
                    records.append(record)
                    continue
                blob = hashlib.new("sha256" if len(oid) == 64 else "sha1", usedforsecurity=False)
                blob.update(f"blob {len(data)}\0".encode("ascii"))
                blob.update(data)
                if mode and blob.hexdigest() == oid and "old_mode" not in record:
                    if metadata is not None:
                        metadata.setdefault("_omitted", {})[path] = (evidence.digest(data), record.get("worktree_mode"))
                    continue
                record["_observed"] = evidence.digest(data)
                records.append(record)
        except (FileNotFoundError, NotADirectoryError):
            missing = {"path": path, "status": "deleted"}
            if tag == "S":
                missing.update(status="tracked", reason="skip-worktree; absent locally")
            elif path not in original:
                missing.update(status="added", index_mode=index_mode, reason="index addition absent from worktree")
            if owner_excluded:
                missing["reason"] = "excluded by --exclude"
            records.append(missing)
        except (OSError, ValueError, RuntimeError):
            records.append({"path": path, "status": "tracked", "reason": "unsafe local target; do not follow or open"})
    return records


def inside_checkout(repo):
    return any((p / ".git").exists() for p in (repo, *repo.parents))


def collect(repo: Path, options, config: dict) -> tuple[dict, list[dict]]:
    meta: dict = {"mode": options.mode}
    try:
        prefix = git(repo, "rev-parse", "--show-prefix")
    except GitError:
        if options.mode != "tree" or inside_checkout(repo):
            raise
        meta["listing"] = "folder walk"
        return meta, walk_folder(repo, config, options)
    if prefix.rstrip(b"\r\n"):
        raise GitError("--repo must name the Git worktree root")
    if options.mode == "tree":
        meta["listing"] = "git ls-files --cached --others --exclude-standard"
        listing = git(repo, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
        return meta, parse_paths(b"\0".join(dict.fromkeys(listing.split(b"\0"))), "existing")
    if options.mode == "workspace":
        try:
            base = git(repo, "rev-parse", "--verify", "HEAD").decode().strip()
        except GitError:
            base = empty_tree(repo)
        meta["base"] = base
        tracked = workspace_changes(repo, base, config, options, meta)
        return meta, tracked + meta.pop("untracked")
    if options.mode == "range":
        target = git(repo, "rev-parse", "--verify", (options.to or "HEAD") + "^{commit}").decode().strip()
        merge_base = git(repo, "merge-base", options.from_ref, target).decode().strip()
        meta.update({"from": options.from_ref, "to": target, "merge_base": merge_base,
                     "diff_args": [*REVIEW_PATCH, merge_base, target, "--"]})
        return meta, parse_name_status(git(repo, "diff", "--name-status", "-z", "--find-renames=100%", merge_base, target, "--"))
    commit = git(repo, "rev-parse", "--verify", f"{options.commit}^{{commit}}").decode().strip()
    try:
        parent = git(repo, "rev-parse", "--verify", f"{commit}^1").decode().strip()
    except GitError:
        headers = git(repo, "cat-file", "commit", commit).split(b"\n\n", 1)[0]
        if any(line.startswith(b"parent ") for line in headers.splitlines()):
            raise GitError("first parent unavailable locally; cannot inventory this commit") from None
        parent = empty_tree(repo)
    meta.update({"commit": commit, "parent": parent,
                 "diff_args": [*REVIEW_PATCH, parent, commit, "--"]})
    return meta, parse_name_status(git(repo, "diff", "--name-status", "-z", "--find-renames=100%", parent, commit, "--"))


def load_history(path):
    if not path:
        return {}
    result = json.loads(Path(path).read_text(encoding="utf-8"))
    if result.get("ok") is not True or not isinstance(result.get("history"), dict):
        raise ValueError("expected successful coverage output with history")
    return result["history"]


def protected_path(path, exclusions):
    return not evidence.safe(path) or is_secret(path, exclusions)


def build_plan(repo: Path, options) -> dict:
    config = {"rule_map": json.loads(RULE_MAP.read_text(encoding="utf-8")),
              "exclusions": json.loads(EXCLUSIONS.read_text(encoding="utf-8"))}
    options.read_head = lambda path: ""
    meta, records = collect(repo, options, config)
    omitted = meta.pop("_omitted", {})
    snapshot = meta.get("commit")
    if options.mode == "range":
        snapshot = meta["to"]
    base = meta.get("base") or meta.get("parent") or meta.get("merge_base")
    protected = lambda path: protected_path(path, config["exclusions"])
    def blocked(path):
        return protected(path) or any_match(options.exclude, path)
    def unsafe_local(path):
        return snapshot is None and not evidence.safe_local_target(repo / path)
    for auxiliary in (options.graph, options.previous):
        if auxiliary and Path(auxiliary).resolve().is_relative_to(repo):
            raise ValueError("use trusted inputs outside the reviewed folder")
    def read(path, ref=snapshot):
        return evidence.read(repo, ref, path, git, blocked)

    def preview(path):
        try:
            return read(path)[:65536].decode("utf-8-sig", "replace")
        except (ValueError, OSError, RuntimeError):
            return ""

    options.read_head = preview
    patterns, skipped = risk.patterns(options.risk_literal)
    files, excluded = [], []
    texts = {}
    admitted = []
    for record in sorted(records, key=lambda record: (record["path"], record["status"])):
        if any(protected(record[field]) for field in ("path", "old_path") if field in record):
            excluded.append({**record, "reason": "secret or unsafe path; never opened"})
        elif "old_path" in record and blocked(record["old_path"]):
            excluded.append({**record, "reason": "old path excluded by --exclude"})
        else:
            admitted.append(record)
    observed = {r["path"]: r.pop("_observed") for r in admitted if "_observed" in r}
    inventory = risk.inventory(admitted)
    for row, record in zip(inventory, admitted):
        if "reason" in record or any_match(options.exclude, record["path"]):
            row["reason"] = record.get("reason", "excluded by --exclude")
            excluded.append({**record, "reason": row["reason"]})
            continue
        verdict, value = classify(record["path"], record["status"], config, options)
        if verdict == "review" and unsafe_local(record["path"]):
            verdict, value = "excluded", "unsafe local target; do not follow or open"
        if verdict != "review":
            row["reason"] = value
            excluded.append({**record, "reason": value})
            continue
        item = {**record, "pages": value, "changed": []}
        files.append(item)
        try:
            capture = item if record["status"] == "untracked" and meta.get("filemode") else None
            data = evidence.read(repo, snapshot, record["path"], git, blocked, record, capture)
            if capture is not None:
                row["worktree_mode"] = item["worktree_mode"]
            new = evidence.lines(data)
            texts[record["path"]] = new
            digest = evidence.digest(data)
            if observed.get(record["path"], digest) != digest:
                raise evidence.StaleSource("workspace bytes changed")
            item["sha256"] = digest
            if options.mode != "tree":
                before = b"" if record["status"] in ("added", "untracked") else read(
                    record.get("old_path", record["path"]), base)
                item["base_sha256"] = evidence.digest(before)
                old_lines = evidence.lines(before)
                changes, item["changed"], complete = evidence.delta(old_lines, new)
                if not complete and not old_lines:
                    # An added file: every line is new, with no diff needed.
                    changes = [("new", number, line) for number, line in enumerate(new, 1)]
                    item["changed"] = [[1, len(new)]] if new else []
                elif not complete:
                    fallback = git_delta(repo, base, snapshot, record, old_lines, new)
                    if fallback is None:
                        raise ValueError
                    changes, item["changed"] = fallback
                item["removed"] = []
                for side, number, _ in changes:
                    if side == "old":
                        if item["removed"] and item["removed"][-1][1] == number - 1:
                            item["removed"][-1][1] = number
                        else:
                            item["removed"].append([number, number])
                risk.scan(row, changes, patterns)
        except evidence.StaleSource:
            item["stale"] = True
            risk.signal(row, "unavailable")
        except (ValueError, OSError, RuntimeError):
            risk.signal(row, "unavailable")
    files.sort(key=lambda item: (item["path"], item["status"]))
    if options.mode != "tree":
        for item in files:
            item["blocks"] = blocks(item["changed"], item.get("removed", []))
    # External calls in the changed lines; the checker wants a cited verdict for each.
    secret = config["exclusions"]["secret_paths"]
    never_read = [*secret["patterns"], *(f"**/{n}" for n in secret["env_file_names"]),
                  *(f"**/{p}*" for p in secret["env_file_prefixes"]),
                  *(g for item in options.exclude for g in expand_braces(item))]
    api_contracts.inventory(files, texts, options.mode == "tree", repo, snapshot, git,
                            snapshot is not None or inside_checkout(repo), never_read, blocked)
    excluded.sort(key=lambda item: (item["path"], item["status"]))
    plan = {"schema_version": 2, "repo": str(repo), **meta, "files": files, "excluded": excluded,
            "snapshot": snapshot, "risk_inventory": inventory, "skipped_patterns": skipped,
            "groups": group_files([item["path"] for item in files], options.group_size),
            "counts": {"files": len(files), "excluded": len(excluded)}, "require_checked": True,
            "require_blocks": options.mode != "tree"}
    paths = [r["path"] for r in admitted]
    plan["impact"] = review_impact.impact(options.graph, plan["groups"], paths,
                                          blocked, read, {item["path"] for item in files if "sha256" in item})
    rules = {str(p.relative_to(SKILL)): evidence.digest(p.read_bytes())
             for folder in ("scripts", "assets", "references")
             for p in (SKILL / folder).rglob("*") if p.is_file() and p.suffix in (".py", ".md", ".json")}
    rules["SKILL.md"] = evidence.digest((SKILL / "SKILL.md").read_bytes())
    settings = [options.exclude, options.include_tests, options.group_size, options.risk_literal, options.context_key]
    plan["fingerprint"] = history.fingerprint(plan, settings, rules)
    previous = load_history(options.previous)
    plan["previous_digest"] = evidence.digest(previous)
    plan["reuse"] = history.reuse(plan, previous)
    if "index_digest" in meta and evidence.digest(evidence.index_listing(repo, git, workspace=True)) != meta["index_digest"]:
        raise GitError("Git index changed or untracked paths changed during planning; rerun with a stable workspace")
    # Unstaged edits do not alter the index. Omitted files have no later verifier.
    for path, (expected_digest, expected_mode) in omitted.items():
        try:
            expected = {"worktree_mode": expected_mode} if expected_mode is not None else None
            current = evidence.read(repo, None, path, git, blocked, expected)
        except evidence.StaleSource as error:
            raise GitError(f"Workspace mode changed for {path!r}; rerun workspace planning") from error
        except (OSError, ValueError, RuntimeError) as error:
            raise GitError(f"Cannot recheck {path!r}; rerun workspace planning") from error
        if evidence.digest(current) != expected_digest:
            raise GitError(f"Workspace content changed for {path!r}; rerun workspace planning")
    plan["plan_id"] = evidence.digest(plan)
    return plan


def parse_args(argv: list[str]):
    parser = argparse.ArgumentParser(description="Build a code review plan from read-only Git data.")
    parser.add_argument("--repo", required=True, help="repository or folder to review")
    parser.add_argument("--mode", choices=["workspace", "range", "commit", "tree"], default="workspace")
    parser.add_argument("--from", dest="from_ref", help="range mode: the branch or commit the change starts from")
    parser.add_argument("--to", help="range mode: the target; defaults to HEAD")
    parser.add_argument("--commit", help="commit mode: the commit to review")
    parser.add_argument("--exclude", action="append", default=[], help="extra glob to leave out; repeatable")
    parser.add_argument("--include-tests", action="store_true",
                        help="tree mode: review test code and fixtures too (a change's own tests are always reviewed)")
    parser.add_argument("--skip-tests", action="store_true",
                        help="leave a change's test code and fixtures out of a workspace, range or commit review")
    parser.add_argument("--group-size", type=int, default=10, help="most files per group (default 10)")
    parser.add_argument("--risk-literal", action="append", default=[], help="owner supplied literal substring")
    parser.add_argument("--graph", help="local dependency graph JSON")
    parser.add_argument("--previous", help="prior successful coverage result")
    parser.add_argument("--context-key", default="", help="version of external review instructions")
    parser.add_argument("--out", help="write the plan here instead of standard output")
    options = parser.parse_args(argv)
    if options.mode == "range" and not options.from_ref:
        parser.error("--mode range needs --from")
    if options.mode == "commit" and not options.commit:
        parser.error("--mode commit needs --commit")
    if options.group_size < 1:
        parser.error("--group-size must be at least 1")
    for name in ("from_ref", "to", "commit"):
        value = getattr(options, name)
        if value is not None and (not value or value.startswith("-") or any(c in value for c in "\0\r\n")):
            parser.error(f"not a usable Git revision: {value!r}")
    options.exclude = [normalize(item) for item in options.exclude]
    if options.include_tests and options.skip_tests:
        parser.error("--include-tests and --skip-tests contradict each other")
    # A change's tests are part of the change: reviewed unless the caller leaves them out.
    options.include_tests = options.include_tests or (options.mode != "tree" and not options.skip_tests)
    return options


def write_plan(path, text):
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf-8", newline="\n",
                                         delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(text)
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def main(argv: list[str] | None = None) -> int:
    try:
        options = parse_args(sys.argv[1:] if argv is None else argv)
    except SystemExit as error:
        return 0 if error.code == 0 else 2
    repo = Path(options.repo).resolve()
    if not repo.is_dir():
        print(f"not a folder: {repo}", file=sys.stderr)
        return 2
    if options.out:
        out = Path(options.out)
        # Replacement changes the directory entry even if its symlink target is outside.
        if out.parent.resolve().is_relative_to(repo) or out.resolve().is_relative_to(repo):
            print(f"refusing to write the plan inside the reviewed folder: {out}", file=sys.stderr)
            return 2
    try:
        plan = build_plan(repo, options)
    except GitError as error:
        print(str(error), file=sys.stderr)
        return 1
    except (OSError, ValueError, KeyError, AttributeError, TypeError):
        print("invalid review inputs or unavailable rules", file=sys.stderr)
        return 2
    text = json.dumps(plan, indent=1) + "\n"
    if options.out:
        try:
            write_plan(Path(options.out), text)
        except OSError as error:
            print(f"cannot write plan: {error}", file=sys.stderr)
            return 2
        print(json.dumps({"out": str(Path(options.out).resolve()), **plan["counts"]}))
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
