"""Follow up on a pull request's earlier review findings: fetch its review threads, place each
finding's lines in the change's history, and check the report's verdict on each one.

A finding is a review thread's first comment: who wrote it, its claim, the file, and the lines it
named on the commit it was made on. For each, read-only `git diff -U0` gives two facts:

- origin, from `git blame` of those lines at the finding's commit: "in_change" when one of this
  change's own commits (its first-parent line from the base) wrote any of them, "merged_in" when
  they came from another branch through a merge, such as an earlier pull request merged into this
  one, "earlier_pull_request" when every commit that wrote them is part of the head of an earlier
  pull request this one is stacked on, "inherited" when they are older than the base, "removed_side" when the comment sits on
  deleted lines, "unavailable" when the commit is not in the local repository;
- since: "changed" when the commit-to-head change touched those lines, "unchanged" (with the
  lines' place at head) when it did not, "file_removed" when head no longer has the file.

The report gives each finding a verdict with a note and its evidence: fixed, open, inherited,
inherited_reachable or invalid. The checker refuses a missing verdict, a verdict without evidence,
an inherited verdict for lines this change's own commits wrote, and a fixed verdict for unchanged lines unless
fixed_at names a line this change made.

GitHub is read through read-only GraphQL queries run by `gh api graphql`, 50 threads or commits per
request, one request at a time; nothing is written to GitHub or Git.
"""
from __future__ import annotations

import html
import json
import re
import subprocess
from pathlib import Path

QUERY = """query($owner: String!, $name: String!, $number: Int!, $after: String) {
  repository(owner: $owner, name: $name) {
    pullRequest(number: $number) {
      baseRefOid headRefOid body
      reviewThreads(first: 50, after: $after) {
        pageInfo { hasNextPage endCursor }
        nodes {
          id isResolved isOutdated path diffSide line startLine originalLine originalStartLine
          comments(first: 1) { nodes { url body author { login } originalCommit { oid } } }
        }
      }
    }
  }
}"""
SLUG = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})/[A-Za-z0-9._-]{1,100}$")
HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", re.M)
VERDICTS = {"fixed", "open", "inherited", "inherited_reachable", "invalid"}
PATCH = ["diff", "--no-ext-diff", "--no-textconv", "--no-color", "--no-renames", "--text", "-U0"]
CLAIM_LIMIT = 4000


def run_gh(args: list[str]) -> bytes:
    """Run a read-only gh command without a console window."""
    queries = [a[len("query="):] for a in args if a.startswith("query=")]
    # Only the operation type decides: a query opens with "query" or "{", never "mutation" or "subscription".
    if args[:2] != ["api", "graphql"] or len(queries) != 1 or not re.match(r"\s*(?:query\b|\{)", queries[0]):
        raise ValueError("only read-only GraphQL queries are run")
    done = subprocess.run(["gh", *args], capture_output=True, timeout=120, check=False, stdin=subprocess.DEVNULL,
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if done.returncode != 0:
        raise RuntimeError(f"gh refused the query: {done.stderr.decode('utf-8', 'replace').strip()}")
    return done.stdout


CODE = re.compile(r"```.*?```|~~~.*?~~~|`[^`\n]+`", re.S)
# A line of bare links. Each blank belongs to one part of the pattern only, so a long line of links that
# ends in other text is given up in one pass; "\s*\|?\s*" took exponential time on such a line.
LINK_LINE = re.compile(r"(?m)^[ \t]*(?:\[[^\]\n]*\]\([^)\n]*\)[ \t]*(?:\|[ \t]*)?)+\r?$")


def claim(body: str) -> str:
    """A comment's text without HTML comments, collapsed details blocks, review bots' badge images and
    markup, or lines of bare links such as "[Dismiss](...) | [View](...)", trimmed. Markdown code, fenced
    or in backticks, is kept as written, so List<String> and x<a && y>b survive."""
    text = re.sub(r"<!--.*?-->", "", body or "", flags=re.S)
    text = re.sub(r"<details>.*?</details>", "", text, flags=re.S)
    kept: list[str] = []

    def hold(match: re.Match) -> str:
        kept.append(match.group(0))
        return f"\0{len(kept) - 1}\0"

    text = CODE.sub(hold, text.replace("\0", ""))
    text = re.sub(r"</?(?:a|img|b|i|em|strong|code|pre|br|p|span|div|sub|sup)\b[^<>]*>", "", text)
    text = html.unescape(text)
    text = LINK_LINE.sub("", text)
    text = re.sub(r"\0(\d+)\0", lambda match: kept[int(match.group(1))], text)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return text[:CLAIM_LIMIT]


def fetch(slug: str, number: int, gh=run_gh) -> dict:
    """Every review thread of a pull request as a finding record."""
    if not SLUG.match(slug) or number < 1:
        raise ValueError("give the repository as owner/name and a pull request number")
    owner, name = slug.split("/")
    findings, after, pull = [], None, None
    while True:
        args = ["api", "graphql", "-F", f"owner={owner}", "-F", f"name={name}", "-F", f"number={number}",
                "-f", f"query={QUERY}"]
        if after:
            args += ["-f", f"after={after}"]
        data = json.loads(gh(args))
        pull = (data.get("data") or {}).get("repository", {}).get("pullRequest")
        if not pull:
            raise ValueError(f"no pull request {slug}#{number}: {data.get('errors')}")
        threads = pull["reviewThreads"]
        for node in threads["nodes"]:
            first = (node["comments"]["nodes"] or [{}])[0]
            end = node.get("originalLine")
            findings.append({
                "id": node["id"], "url": first.get("url"), "author": (first.get("author") or {}).get("login"),
                "resolved": node["isResolved"], "outdated": node["isOutdated"], "path": node["path"],
                "side": node.get("diffSide"), "commit": (first.get("originalCommit") or {}).get("oid"),
                "lines": [node.get("originalStartLine") or end, end] if end else None,
                "claim": claim(first.get("body", ""))})
        if not threads["pageInfo"]["hasNextPage"]:
            break
        after = threads["pageInfo"]["endCursor"]
    return {"repository": slug, "pull_request": number, "base": pull["baseRefOid"], "head": pull["headRefOid"], "stacked_on": stacked_on(pull.get("body", "")),
            "findings": findings}


def hunks(patch: bytes) -> list[tuple[int, int, int, int]]:
    """(old start, old count, new start, new count) for each hunk of a zero-context patch."""
    return [(int(a), int(b) if b else 1, int(c), int(d) if d else 1)
            for a, b, c, d in HUNK.findall(patch.decode("utf-8", "replace"))]


def touched(spans, lo: int, hi: int, old_side: bool) -> bool:
    """Whether a patch changes lines lo..hi of its old side (old_side) or its new side."""
    for a, b, c, d in spans:
        start, count = (a, b) if old_side else (c, d)
        if count == 0:
            # A pure insertion or deletion sits after line `start` on this side.
            if lo <= start < hi:
                return True
        elif start <= hi and start + count - 1 >= lo:
            return True
    return False


def shift(spans, line: int) -> int:
    """Where an untouched old-side line lands on the new side."""
    offset = 0
    for a, b, c, d in spans:
        if (a + b - 1 if b else a) < line:
            offset += d - b
    return line + offset


def blame(repo: Path, commit: str, path: str, lo: int, hi: int, git) -> list[dict]:
    """The commits that wrote lines lo..hi of path at commit, each with its subject."""
    output = git(repo, "blame", "--porcelain", "-L", f"{lo},{hi}", commit, "--", path).decode("utf-8", "replace")
    found: dict[str, str] = {}
    current = None
    for line in output.splitlines():
        header = re.match(r"^([0-9a-f]{40}) \d+ \d+", line)
        if header:
            current = header.group(1)
            found.setdefault(current, "")
        elif line.startswith("summary ") and current:
            found[current] = line[len("summary "):]
    return [{"commit": sha, "summary": text} for sha, text in found.items()]


_ranges: dict[tuple, tuple[set, set]] = {}


def ranges(repo: Path, base: str, commit: str, git) -> tuple[set, set]:
    """This change's own commits up to commit (its first-parent line from base) and the commits
    that merges brought into it from other branches."""
    key = (str(repo), base, commit)
    if key not in _ranges:
        every = set(git(repo, "rev-list", f"{base}..{commit}").decode().split())
        own = set(git(repo, "rev-list", "--first-parent", f"{base}..{commit}").decode().split())
        _ranges[key] = (own, every - own)
    return _ranges[key]


def provenance(repo: Path, record: dict, base: str, head: str, git) -> dict:
    """Add origin and since facts to each finding; base and head are the plan's revisions."""
    def exists(rev, path=None):
        try:
            git(repo, "rev-parse", "--verify", "--quiet", f"{rev}^{{commit}}" if path is None else f"{rev}:{path}")
            return True
        except Exception:  # noqa: BLE001 - any failure means the object is not available
            return False

    for finding in record["findings"]:
        commit, path, lines = finding.get("commit"), finding.get("path"), finding.get("lines")
        facts = {"base": base, "head": head}
        finding["facts"] = facts
        if not commit or not lines or not exists(commit):
            facts.update(origin="unavailable", since="unavailable")
            continue
        lo, hi = lines
        if finding.get("side") == "LEFT":
            facts["origin"] = "removed_side"
        else:
            authors = blame(repo, commit, path, lo, hi, git)
            own, merged = ranges(repo, base, commit, git)
            facts["introduced_by"] = authors
            shas = {a["commit"] for a in authors}
            facts["origin"] = "in_change" if shas & own else "merged_in" if shas & merged else "inherited"
        if not exists(head, path):
            facts["since"] = "file_removed"
        elif finding.get("side") == "LEFT":
            facts["since"] = "unavailable"
        else:
            spans = hunks(git(repo, *PATCH, commit, head, "--", path))
            if touched(spans, lo, hi, old_side=True):
                facts["since"] = "changed"
            else:
                facts.update(since="unchanged", head_lines=[shift(spans, lo), shift(spans, hi)])
    return record


STACKED = re.compile(r"(?i)\b(?:stacked|built|based)\s+on\s+(?:top\s+of\s+)?#(\d+)")


def stacked_on(body: str) -> list[int]:
    """Earlier pull requests a description says this one is stacked, built or based on."""
    return sorted({int(n) for n in STACKED.findall(body or "")})


def attribute(record: dict, repo: Path, git, earlier: list[int], gh=run_gh) -> dict:
    """Mark findings whose lines an earlier pull request wrote. Each earlier pull request's head comes
    from GitHub; when every commit that wrote a finding's lines is part of one of those heads, its
    origin becomes "earlier_pull_request", even if those commits lie on this branch's own line."""
    owner, name = record["repository"].split("/")
    numbers = sorted({int(n) for n in earlier if int(n) != record["pull_request"]})
    record["earlier_pull_requests"] = {}
    if not numbers:
        return record
    fields = " ".join(f"p{n}: pullRequest(number: {n}) {{ headRefOid }}" for n in numbers[:50])
    query = f"query($owner: String!, $name: String!) {{ repository(owner: $owner, name: $name) {{ {fields} }} }}"
    data = json.loads(gh(["api", "graphql", "-F", f"owner={owner}", "-F", f"name={name}", "-f", f"query={query}"]))
    repository = (data.get("data") or {}).get("repository") or {}
    heads = {n: (repository.get(f"p{n}") or {}).get("headRefOid") for n in numbers[:50]}
    record["earlier_pull_requests"] = heads

    def within(sha, head):
        try:
            git(repo, "merge-base", "--is-ancestor", sha, head)
            return True
        except Exception:  # noqa: BLE001 - not an ancestor, or the head is not in the local repository
            return False

    for finding in record["findings"]:
        facts = finding.get("facts", {})
        writers = facts.get("introduced_by", [])
        if not writers or facts.get("origin") not in ("in_change", "merged_in"):
            continue
        owners = []
        for writer in writers:
            found = [n for n, head in heads.items() if head and within(writer["commit"], head)]
            writer["pull_request"] = min(found) if found else None
            owners.append(writer["pull_request"])
        if None not in owners:
            facts["origin"] = "earlier_pull_request"
            facts["pull_requests"] = sorted(set(owners))
    return record


def changed_at(plan: dict, where: str) -> bool:
    """Whether path:line is a line the plan records as changed."""
    path, _, number = str(where).rpartition(":")
    if not number.isdigit():
        return False
    line = int(number)
    return any(item["path"] == path and any(a <= line <= b for a, b in item.get("changed", []))
               for item in plan.get("files", []))


def check(plan: dict, prior: dict, report: dict, add) -> None:
    """Add a problem for each prior finding the report leaves without a valid verdict."""
    if prior.get("plan_id") != plan.get("plan_id"):
        add("prior_mismatch", "the prior findings were placed against another plan; run prior_findings again")
        return
    verdicts = report.get("prior") if isinstance(report.get("prior"), dict) else {}
    for finding in prior.get("findings", []):
        ident, facts = finding["id"], finding.get("facts", {})
        label = f"prior {ident} ({finding.get('path')})"
        entry = verdicts.get(ident)
        if not isinstance(entry, dict) or not str(entry.get("note", "")).strip():
            add("unchecked_prior", f"{label} has no verdict with a note")
            continue
        verdict = entry.get("verdict")
        if verdict not in VERDICTS:
            add("bad_prior_verdict", f"{label}: verdict must be one of {sorted(VERDICTS)}, not {verdict!r}")
            continue
        evidence = entry.get("evidence")
        if not isinstance(evidence, list) or not any(str(e).strip() for e in evidence):
            add("prior_without_evidence", f"{label}: list the tool calls, lines or sections that decided it")
        if verdict.startswith("inherited") and facts.get("origin") == "in_change":
            add("prior_not_inherited", f"{label}: this change's own commits wrote those lines")
        if verdict == "fixed" and facts.get("since") == "unchanged" and not changed_at(plan, entry.get("fixed_at", "")):
            add("prior_fix_not_shown", f"{label}: its lines are unchanged since the finding; give fixed_at, "
                                       "a path:line this change made")
