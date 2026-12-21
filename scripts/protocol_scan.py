"""Find the protocols and platform APIs a planned change talks to, and propose the specs to fetch.

Usage:
  python protocol_scan.py --plan PLAN.json [--research DIR] [--signals FILE] [--window N] [--out FILE]

Reads the planned files, from the plan's snapshot commit for a revision plan or from disk for a
workspace or folder plan, only when their bytes still match the plan's sha256, and searches the changed lines and the --window lines around them (default 20; the whole
file in tree mode) for each protocol's signals in assets/protocol-signals.json. It then searches the
research store (--research, else the RESEARCH environment variable) for SUMMARY_*.md files that name
the protocol, one of its aliases or one of its sources. A summary can add signals of its own with a
line that starts "Signals:" followed by literal strings separated by commas.

The result is JSON: for each protocol found, the files and lines that matched, the summaries already
in the store, and the official sources no summary or record cites yet, as fetch proposals. Files that
changed since the plan, or could not be read, are listed with the reason.

Uses no network. For a revision plan it runs only the planner's read-only `git cat-file`, hidden and
with optional locks off; it runs nothing else. Writes only --out or standard output.
Exit status: 0 result written, 2 bad arguments or unreadable plan, signal list or store.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))
import review_evidence as evidence  # noqa: E402
import review_plan  # noqa: E402

SIGNALS = SKILL / "assets" / "protocol-signals.json"
MOST_HITS = 5
MOST_FILE_BYTES = 8 * 1024 * 1024


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def read_source(repo: Path, snapshot: str | None, path: str) -> bytes:
    """The planned bytes: the committed blob for a revision plan, else the file on disk."""
    if snapshot:
        return evidence.read(repo, snapshot, path, review_plan.git, lambda _: False)
    target = repo / path
    if target.is_symlink() or target.stat().st_size > MOST_FILE_BYTES:
        raise ValueError("link or larger than 8 MiB")
    return target.read_bytes()


def store_summaries(store: Path | None) -> list[tuple[Path, str]]:
    """Every SUMMARY_*.md in the store with its text, plus the text of the records beside it."""
    if store is None:
        return []
    found = []
    for summary in sorted(store.rglob("SUMMARY_*.md")):
        parts = [summary.read_text(encoding="utf-8", errors="replace")]
        for record in summary.parent.glob("*.json"):
            if record.name.endswith((".study.json", ".opinion.json", ".documentation.json")):
                parts.append(record.read_text(encoding="utf-8", errors="replace"))
        found.append((summary, "\n".join(parts)))
    return found


def learned_signals(text: str) -> list[str]:
    signals = []
    for line in text.splitlines():
        if line.strip().lower().startswith("signals:"):
            signals += [re.escape(s.strip().strip("`")) for s in line.split(":", 1)[1].split(",") if s.strip()]
    return signals


def names_protocol(text: str, protocol: dict) -> bool:
    lowered = text.lower()
    return any(name.lower() in lowered for name in [protocol["name"], *protocol.get("aliases", [])])


def windows(item: dict, total: int, window: int, tree: bool) -> list[tuple[int, int]]:
    if tree or not item.get("changed"):
        return [(1, total)] if tree else []
    return [(max(1, lo - window), min(total, hi + window)) for lo, hi in item["changed"]]


def scan(plan: dict, protocols: list[dict], store: Path | None, window: int) -> dict:
    repo = Path(plan["repo"])
    tree = plan.get("mode") == "tree"
    summaries = store_summaries(store)
    patterns = {}
    for protocol in protocols:
        extra = [s for path, text in summaries if names_protocol(text, protocol) for s in learned_signals(text)]
        patterns[protocol["name"]] = [re.compile(s) for s in [*protocol["signals"], *extra]]
    hits: dict[str, list[dict]] = {p["name"]: [] for p in protocols}
    unread = []
    for item in plan.get("files", []):
        try:
            data = read_source(repo, plan.get("snapshot"), item["path"])
        except (OSError, ValueError, review_plan.GitError) as error:
            unread.append({"path": item["path"], "reason": f"unreadable: {getattr(error, 'strerror', None) or error}"})
            continue
        if item.get("sha256") and hashlib.sha256(data).hexdigest() != item["sha256"]:
            unread.append({"path": item["path"], "reason": "bytes differ from the plan"})
            continue
        lines = data.decode("utf-8", errors="replace").splitlines()
        for lo, hi in windows(item, len(lines), window, tree):
            for number in range(lo, hi + 1):
                text = lines[number - 1]
                for protocol in protocols:
                    found = hits[protocol["name"]]
                    if len(found) >= MOST_HITS or any(h["path"] == item["path"] and h["line"] == number for h in found):
                        continue
                    for pattern in patterns[protocol["name"]]:
                        match = pattern.search(text)
                        if match:
                            found.append({"path": item["path"], "line": number, "signal": match.group(0)})
                            break
    result = []
    for protocol in protocols:
        if not hits[protocol["name"]]:
            continue
        known = [(path, text) for path, text in summaries if names_protocol(text, protocol)
                 or any(source in text for source in protocol["sources"])]
        cited = "\n".join(text for _, text in known)
        result.append({
            "protocol": protocol["name"],
            "matches": hits[protocol["name"]],
            "summaries": [str(path) for path, _ in known],
            "fetch": [{"url": url, "kind": "documentation", "field": f"computer_science/{protocol['sub_topic']}"}
                      for url in protocol["sources"] if url not in cited],
        })
    return {"schema_version": 1, "plan_id": plan.get("plan_id"), "store": str(store) if store else None,
            "protocols": result, "unread": unread}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--plan", required=True, type=Path)
    parser.add_argument("--research", type=Path, default=None)
    parser.add_argument("--signals", type=Path, default=SIGNALS)
    parser.add_argument("--window", type=int, default=20)
    parser.add_argument("--out", type=Path)
    options = parser.parse_args(argv)
    store = options.research or (Path(os.environ["RESEARCH"]) if os.environ.get("RESEARCH") else None)
    try:
        plan = load_json(options.plan)
        protocols = load_json(options.signals)["protocols"]
        if store is not None and not store.is_dir():
            raise OSError(f"research store not found: {store}")
    except (OSError, ValueError, KeyError) as error:
        print(f"protocol_scan: {error}", file=sys.stderr)
        return 2
    if options.window < 0:
        print("protocol_scan: --window must be 0 or more", file=sys.stderr)
        return 2
    text = json.dumps(scan(plan, protocols, store, options.window), indent=2, ensure_ascii=False) + "\n"
    if options.out:
        options.out.write_text(text, encoding="utf-8", newline="\n")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
