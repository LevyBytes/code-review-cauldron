"""Bind evidence to a reviewed snapshot. Never execute source or submitted replacements."""
import hashlib
import os
import stat
from contextlib import contextmanager
import json
import re
import warnings
from pathlib import Path, PurePosixPath

LIMIT = 2_000_000


def digest(value):
    raw = value if isinstance(value, bytes) else json.dumps(value, sort_keys=True).encode()
    return hashlib.sha256(raw).hexdigest()


def safe(path):
    return (isinstance(path, str) and path and ".git" not in path.lower().split("/")
            and not any(c in path for c in "\\:\0\r\n")
            and not PurePosixPath(path).is_absolute()
            and all(part and part not in {".", ".."} and part.rstrip(" .") == part
                    for part in path.lower().split("/")))


def safe_local_target(target):
    """Reject indirect and nonregular targets before assigning a local read."""
    try:
        return (not target.is_symlink() and target.resolve(strict=True) == target
                and target.is_file() and target.stat().st_nlink == 1)
    except (OSError, RuntimeError):
        return False


@contextmanager
def verified_local_file(target):
    """Bind validation and reads to one open regular file, including on Windows."""
    initial = target.lstat()
    if not stat.S_ISREG(initial.st_mode) or initial.st_nlink != 1 or target.resolve(strict=True) != target:
        raise ValueError("unsafe local target")
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(target, flags), "rb") as handle:
        opened = os.fstat(handle.fileno())
        if (not os.path.samestat(initial, opened) or not stat.S_ISREG(opened.st_mode)
                or opened.st_nlink != 1):
            raise ValueError("local target changed")
        yield handle, opened


def index_listing(repo, git, *, workspace=False):
    extra = ("--others", "--exclude-standard") if workspace else ()
    return git(repo, "ls-files", "-t", "-z", "--cached", "--stage", *extra)


def index_entries(repo, git, metadata=None):
    """Return the skip flag and stage-zero mode, retaining literal Git names."""
    entries = {}
    listing = index_listing(repo, git, workspace=metadata is not None)
    if metadata is not None:
        metadata["index_digest"] = digest(listing)
        metadata["untracked"] = []
    for entry in listing.split(b"\0"):
        if metadata is not None and entry.startswith(b"? "):
            metadata["untracked"].append({"path": entry[2:].decode("utf-8", "surrogateescape"),
                                          "status": "untracked"})
            continue
        if entry:
            header, raw_path = entry.split(b"\t", 1)
            tag, mode, _, stage = header.decode("ascii").split()
            entries[raw_path.decode("utf-8", "surrogateescape")] = (tag, mode if stage == "0" else None)
    return entries


def executable_mode(info):
    return "100755" if info.st_mode & 0o100 else "100644"


class StaleSource(ValueError):
    """A workspace item changed between collection and evidence capture."""


def read(repo, ref, path, git, protected, expected=None, capture_mode=None):
    if not safe(path) or protected(path):
        raise ValueError("protected or unsafe source")
    if ref:
        if not re.fullmatch(r"[a-f0-9]{40}|[a-f0-9]{64}", ref):
            raise ValueError("expected a resolved revision")
        spec = f"{ref}:{path}"
        if int(git(repo, "cat-file", "-s", spec)) > LIMIT:
            raise ValueError("oversized blob")
        return git(repo, "cat-file", "blob", spec)
    target = repo / path
    with verified_local_file(target) as (handle, info):
        if capture_mode is not None:
            capture_mode["worktree_mode"] = executable_mode(info)
        if info.st_size > LIMIT:
            raise ValueError("oversized file")
        data = handle.read(LIMIT + 1)
        if expected and "worktree_mode" in expected and expected["worktree_mode"] != executable_mode(info):
            raise StaleSource("workspace mode changed")
        return data


def lines(data):
    if len(data) > LIMIT or b"\0" in data:
        raise ValueError("unsupported content")
    text = data.decode("utf-8-sig").replace("\r\n", "\n")
    return text.removesuffix("\n").split("\n") if text else []


def delta(old, new):
    """Compare exact lines. Bound quadratic work on large inputs with a conservative fallback."""
    from difflib import SequenceMatcher
    if old == new:
        return [], [], True
    if len(old) * len(new) > 12_000_000 or len(old) + len(new) > 50000:
        return [], [], False
    changes, spans = [], []
    for tag, a, b, c, d in SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        if d > c:
            spans.append([c + 1, d])
        changes.extend(("old", i + 1, old[i]) for i in range(a, b))
        changes.extend(("new", i + 1, new[i]) for i in range(c, d))
    return changes, spans, True


def present(value):
    return isinstance(value, str) and bool(value.strip())


def syntax(source):
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", SyntaxWarning)
            compile(source, "<review>", "exec", dont_inherit=True)
        return True
    except (SyntaxError, ValueError, RecursionError, OverflowError):
        return False


def replacement(path, source, start, end, code):
    if not isinstance(code, str) or len(code) > LIMIT:
        return "invalid_replacement"
    parts = code.replace("\r\n", "\n").removesuffix("\n").split("\n") if code else []
    def indent(block):
        first = next((line for line in block if line.strip()), "")
        return first[:len(first) - len(first.lstrip(" \t"))]
    if parts and any(line.strip() for line in source[start:end]) and indent(source[start:end]) != indent(parts):
        return "indentation_mismatch"
    if not path.lower().endswith((".py", ".pyi")):
        return "parser_unavailable"
    if not syntax("\n".join(source)):
        return "preexisting_syntax_error"
    return "valid" if syntax("\n".join(source[:start] + parts + source[end:])) else "new_syntax_error"


def verify(plan, report, repo, git, protected, add):
    files = {item["path"]: item for item in plan["files"]}
    sources, results = {}, []
    reviewed = {f["path"] for f in report["files"] if f.get("state") == "reviewed"}
    if plan.get("snapshot"):
        for path in sorted(reviewed & files.keys()):
            if "sha256" not in files[path]:
                add("stale_or_unavailable", path)
    else:
        indexed = {}
        if any("index_mode" in files[p] for p in reviewed & files.keys()):
            try:
                indexed = index_entries(repo, git)
            except (OSError, RuntimeError, ValueError):
                indexed = None
        for path in reviewed & files.keys():
            try:
                if "index_mode" in files[path] and (
                        indexed is None or path not in indexed or indexed[path][1] != files[path]["index_mode"]):
                    raise StaleSource("index mode changed")
                data = read(repo, None, path, git, protected, files[path])
                if files[path].get("sha256") != digest(data):
                    raise ValueError
            except (OSError, ValueError, RuntimeError):
                add("stale_or_unavailable", path)
    for finding in report.get("findings", []):
        path = finding.get("path")
        if path not in files:
            continue
        item = files[path]
        for key in ("id", "behavior", "evidence", "severity", "category"):
            if not present(finding.get(key)):
                add("missing_" + key, path)
        a, b = finding.get("start_line"), finding.get("end_line", finding.get("start_line"))
        if type(a) is not int or type(b) is not int or not 1 <= a <= b:
            add("bad_anchor", path)
            continue
        try:
            if path not in sources:
                sources.clear()
                data = read(repo, plan.get("snapshot"), path, git, protected, item)
                if digest(data) != item.get("sha256"):
                    raise ValueError("stale")
                sources[path] = lines(data)
            source = sources[path]
        except (OSError, ValueError, RuntimeError):
            add("stale_or_unavailable", path)
            continue
        if b > len(source):
            add("outside_source", path)
            continue
        if plan["mode"] != "tree" and not any(lo <= b and hi >= a for lo, hi in item.get("changed", [])):
            link = finding.get("dependency", {})
            target = files.get(link.get("path"))
            spans = "removed" if link.get("side") == "old" else "changed"
            if (not target or target["path"] not in reviewed or type(link.get("line")) is not int
                    or not present(link.get("reason"))
                    or not any(lo <= link["line"] <= hi for lo, hi in target.get(spans, []))):
                add("missing_change_link", path)
        if "existing_code" in finding and finding["existing_code"] != "\n".join(source[a-1:b]):
            add("quote_mismatch", path)
        if "improved_code" in finding:
            state = replacement(path, source, a-1, b, finding["improved_code"])
            results.append({"id": finding.get("id"), "syntax": state})
            if state not in ("valid", "parser_unavailable", "preexisting_syntax_error"):
                add(state, path)
            if (finding.get("fix_status") not in ("supported", "unverified", "ineffective")
                    or not present(finding.get("fix_evidence"))):
                add("missing_fix_assessment", path)
    return results
