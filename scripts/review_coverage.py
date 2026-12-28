"""Check a review report record against its plan before the report is written for people.

Usage:
  python review_coverage.py --repo PATH --plan PLAN.json --report REPORT.json [--previous RESULT.json [--check-only]]

Checks that every planned file is accounted for exactly once as reviewed or skipped with a reason, that
findings point at reviewed files with valid line ranges, categories and severities, and that the summary
numbers add up. Version 2 also verifies source evidence against an explicit repository.
Prints a JSON result. Exit status: 0 accepted (check complete separately), 1 problems found, 2 unreadable or malformed input.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import review_plan
import review_history
import review_merge
import review_evidence as evidence
import api_contracts
import prior_findings

CATEGORIES = {"bug", "security", "performance", "maintainability", "test", "style", "documentation", "other"}
SEVERITIES = {"critical", "high", "medium", "low"}
STATES = {"reviewed", "skipped"}


# The questions of references/review-method/tracing-a-file.md and the state-chain paths. A block is attacked,
# not only described: each tried case puts the block in a concrete state and says what the code then does.
QUESTIONS = {"data-flow", "edge-values", "repetition", "concurrency", "partial-failure", "signatures", "delegation",
             "replacements", "error-path", "timeout", "cancellation", "callers"}
VERDICTS = {"holds", "finding", "pending"}
MIN_TRIED = 2


def untried(tried) -> str | None:
    """Why a block's tried cases fall short, or None: at least MIN_TRIED cases on distinct questions, each
    with a concrete case, the outcome the code gives it, and a verdict."""
    if not isinstance(tried, list) or len(tried) < MIN_TRIED:
        return f"tried needs at least {MIN_TRIED} concrete cases, each on a different question"
    asked = set()
    for case in tried:
        if not isinstance(case, dict) or case.get("question") not in QUESTIONS:
            return f"each tried case names a question from {sorted(QUESTIONS)}"
        if not all(evidence.present(case.get(f)) for f in ("case", "outcome")):
            return "each tried case gives the concrete case (values, states, order of events) and its outcome"
        if case.get("verdict") not in VERDICTS:
            return f"each tried case ends with a verdict: {sorted(VERDICTS)}"
        asked.add(case["question"])
    if len(asked) < MIN_TRIED:
        return f"tried cases cover at least {MIN_TRIED} different questions"
    return None


def is_line(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 1


def check(plan: dict, report: dict) -> tuple[list[dict], dict]:
    problems: list[dict] = []

    def add(code: str, detail: str) -> None:
        problems.append({"code": code, "detail": detail})

    planned = {(item["path"], item["status"]) for item in plan.get("files", [])}
    pages = {(item["path"], item["status"]): item.get("pages", []) for item in plan.get("files", [])}
    blocks = {(item["path"], item["status"]): item.get("blocks", []) for item in plan.get("files", [])}
    seen: dict[tuple[str, str], dict] = {}
    for entry in report.get("files", []):
        status = entry.get("status")
        key = (entry.get("path"), review_plan.STATUS.get(status, status))
        if key in seen:
            add("duplicate_file", f"{key[0]} ({key[1]}) is listed more than once")
            continue
        seen[key] = entry
        if key not in planned:
            add("unknown_file", f"{key[0]} ({key[1]}) is not in the plan")
        state = entry.get("state")
        if state not in STATES:
            add("bad_state", f"{key[0]}: state must be reviewed or skipped, not {state!r}")
        if state == "skipped" and not evidence.present(entry.get("reason")):
            add("skipped_without_reason", f"{key[0]} is skipped without a reason")
        if state == "reviewed" and plan.get("require_checked") and key in pages:
            checked = entry.get("checked")
            notes = checked if isinstance(checked, dict) else {}
            for page in pages[key]:
                if not evidence.present(notes.get(page)):
                    add("unchecked_page", f"{key[0]}: no note on what {page} found or ruled out")
        if state == "reviewed" and plan.get("require_blocks") and blocks.get(key):
            explained = entry.get("blocks") if isinstance(entry.get("blocks"), dict) else {}
            for block in blocks[key]:
                note = explained.get(block)
                if not isinstance(note, dict) or not all(evidence.present(note.get(f)) for f in ("behavior", "traced")):
                    add("unchecked_block", f"{key[0]}: block {block} needs behavior (what it did before and does "
                        "now) and traced (its enclosing function and the callers or paths through it checked)")
                    continue
                problem = untried(note.get("tried"))
                if problem:
                    add("untried_block", f"{key[0]}: block {block}: {problem}")
    for path, status in sorted(planned - set(seen)):
        add("missing_file", f"{path} ({status}) from the plan is neither reviewed nor skipped")

    reviewed = {path for (path, _), entry in seen.items() if entry.get("state") == "reviewed"}
    planned_paths = {path for path, _ in planned}
    for number, finding in enumerate(report.get("findings", []), start=1):
        label = f"finding {number}"
        path = finding.get("path")
        if path not in planned_paths:
            add("finding_unknown_path", f"{label} names {path!r}, which is not in the plan")
        elif path not in reviewed:
            add("finding_not_reviewed", f"{label} is on {path}, which is not marked reviewed")
        if not evidence.present(finding.get("content")):
            add("missing_content", f"{label} has no content")
        start, end = finding.get("start_line"), finding.get("end_line")
        if start is not None or end is not None:
            if not is_line(start) or not is_line(end if end is not None else start) \
                    or (end is not None and end < start):
                add("bad_line_range", f"{label}: start_line {start!r} and end_line {end!r} are not a valid range")
        if "category" in finding and finding["category"] not in CATEGORIES:
            add("bad_category", f"{label}: category {finding['category']!r} is not one of {sorted(CATEGORIES)}")
        if "severity" in finding and finding["severity"] not in SEVERITIES:
            add("bad_severity", f"{label}: severity {finding['severity']!r} is not one of {sorted(SEVERITIES)}")
        confidence = finding.get("confidence")
        if confidence is not None and not (isinstance(confidence, int) and not isinstance(confidence, bool)
                                           and 0 <= confidence <= 10):
            add("bad_confidence", f"{label}: confidence must be a whole number from 0 to 10")
        if finding.get("improved_code") is not None and finding.get("existing_code") is None:
            add("improved_without_existing", f"{label} has improved_code without existing_code")
        if finding.get("existing_code") is not None and len(str(finding["existing_code"]).splitlines()) > 10:
            add("existing_code_too_long", f"{label}: suggested fixes cover at most ten lines")

    total = len(planned)
    done = sum(1 for key, entry in seen.items() if key in planned and entry.get("state") == "reviewed")
    skipped = sum(1 for key, entry in seen.items() if key in planned and entry.get("state") == "skipped")
    expected = {"total_files": total, "reviewed_files": done, "skipped_files": skipped,
                "coverage_rate": round(done / total, 4) if total else 1.0}
    summary = report.get("summary", {})
    for field in ("total_files", "reviewed_files", "skipped_files"):
        if type(summary.get(field)) is not int or summary.get(field) != expected[field]:
            add("summary_mismatch", f"summary {field} is {summary.get(field)!r}; the record gives {expected[field]}")
    rate = summary.get("coverage_rate")
    if type(rate) not in (int, float) or not math.isfinite(rate) or abs(rate - expected["coverage_rate"]) > 0.001:
        add("summary_mismatch", f"summary coverage_rate is {rate!r}; the record gives {expected['coverage_rate']}")
    return problems, expected


def validate(plan, report, repo, previous, store=None, prior=None):
    for record in (plan, report):
        version = record.get("schema_version", 1)
        if type(version) is not int or version not in (1, 2):
            raise ValueError("schema_version must be the integer 1 or 2")
    if report.get("schema_version", plan.get("schema_version", 1)) != plan.get("schema_version", 1):
        raise ValueError("report and plan schema versions differ")
    if plan.get("schema_version", 1) == 1 and "risk_inventory" not in plan:
        problems, expected = check(plan, report)
        return {"ok": not problems, "expected_summary": expected, "problems": problems}
    if plan["schema_version"] != 2 or not repo or str(Path(repo).resolve()) != plan["repo"]:
        raise ValueError("version 2 requires the original --repo")
    if evidence.digest(previous) != plan["previous_digest"]:
        raise ValueError("supply the same --previous as the planner")
    problems = []
    def add(code, detail):
        problems.append({"code": code, "detail": detail})

    expected_id = evidence.digest({k: v for k, v in plan.items() if k != "plan_id"})
    if plan.get("plan_id") != expected_id or report.get("plan_id") != expected_id:
        add("plan_mismatch", "regenerate the plan and review its current contents before submitting")
        return {"ok": False, "complete": False, "problems": problems}
    merged = review_merge.combine(plan, report, add)
    issues, expected = check(plan, merged)
    problems.extend(issues)
    store = Path(store) if store else (Path(os.environ["RESEARCH"]) if os.environ.get("RESEARCH") else None)
    def read_line(path, number):
        try:
            data = evidence.read(Path(repo).resolve(), plan.get("snapshot"), path, review_plan.git,
                                 lambda p: review_plan.protected_path(p, load(review_plan.EXCLUSIONS)))
            lines = evidence.lines(data)
        except (OSError, ValueError, RuntimeError):
            return None
        return lines[number - 1] if 1 <= number <= len(lines) else None
    api_contracts.check(plan, merged, store, read_line, add)
    if prior is not None:
        prior_findings.check(plan, prior, merged, add)
    required = {s["id"] for row in plan["risk_inventory"] for s in row["signals"]}
    seen = set()
    for entry in merged.get("dispositions", []):
        key = entry["id"]
        if key in seen or key not in required:
            add("unexpected_signal", key)
        if entry.get("state") not in ("confirmed", "harmless", "unverified") or not evidence.present(entry.get("evidence")):
            add("bad_disposition", key)
        seen.add(key)
    for key in sorted(required - seen):
        add("missing_disposition", key)
    exclusions = load(review_plan.EXCLUSIONS)
    protected = lambda path: review_plan.protected_path(path, exclusions)
    observations = [entry for finding in merged["findings"] for entry in finding["observations"]]
    if observations:
        duplicates = check(plan, dict(merged, findings=observations))[0]
        problems.extend(issue for issue in duplicates if issue not in problems)
    results = evidence.verify(plan, {"files": merged["files"], "findings": observations},
                              Path(repo).resolve(), review_plan.git, protected, add)
    verified = all(r["syntax"] == "valid" for r in results) and all(
        f.get("fix_status") != "unverified" for f in observations)
    complete = verified and not problems and not expected["skipped_files"] and not plan["skipped_patterns"] and all(
        d["state"] != "unverified" for d in merged.get("dispositions", []))
    state = review_history.reconcile(plan, merged, previous, complete, add)
    state["plan_id"] = expected_id
    state["previous_digest"] = plan["previous_digest"]
    state["complete"] = complete and all(i["state"] != "unverified" for i in state["items"].values())
    result = {"ok": not problems, "complete": state["complete"] and not problems, "expected_summary": expected,
              "problems": problems, "replacements": results, "conflicts": merged["conflicts"]}
    if not problems:
        result.update(history=state, report=merged)
    return result


def load(path: str) -> dict:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path} does not hold a JSON object")
    return data


def successor_path(previous, parent):
    return Path(previous).resolve(strict=True).parent / f"review-{parent}.json"


def save_successor(previous, result):
    """Publish one complete successor per predecessor in the history directory."""
    destination = successor_path(previous, result["history"]["previous_digest"])
    directory = destination.parent
    result["history_file"] = str(destination)
    with tempfile.NamedTemporaryFile(dir=directory, mode="w", encoding="utf-8",
                                     newline="\n", delete_on_close=False) as stream:
        json.dump(result, stream, indent=1)
        stream.write("\n")
        stream.close()
        try:
            os.link(stream.name, destination)
        except FileExistsError:
            raise ValueError(f"History already advanced. Replan with --previous {destination}") from None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check a review report record against its plan.")
    parser.add_argument("--plan", required=True, help="plan.json from review_plan.py")
    parser.add_argument("--report", required=True, help="report.json written during the review")
    parser.add_argument("--repo", help="original repository, required for version 2")
    parser.add_argument("--previous", help="same coverage result supplied to the planner")
    parser.add_argument("--research", help="research store for cited sections; defaults to RESEARCH")
    parser.add_argument("--prior", help="prior.json from prior_findings; every finding in it needs a verdict")
    parser.add_argument("--check-only", action="store_true",
                        help="check and reconcile against --previous without publishing a successor")
    try:
        options = parser.parse_args(sys.argv[1:] if argv is None else argv)
    except SystemExit as error:
        return 0 if error.code == 0 else 2
    try:
        if options.repo and any(Path(path).resolve().is_relative_to(Path(options.repo).resolve())
                                for path in (options.plan, options.report, options.previous) if path):
            raise ValueError("keep review records outside the reviewed folder")
        plan, report = load(options.plan), load(options.report)
        previous = review_plan.load_history(options.previous)
        if options.previous and not options.check_only:
            existing = successor_path(options.previous, evidence.digest(previous))
            if existing.exists():
                raise ValueError(f"History already advanced. Replan with --previous {existing}")
        prior = load(options.prior) if options.prior else None
        result = validate(plan, report, options.repo, previous, options.research, prior)
        if options.previous and not options.check_only and result["ok"] and "history" in result:
            save_successor(options.previous, result)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, OverflowError, RecursionError) as error:
        print(json.dumps({"ok": False, "error": str(error)}))
        return 2
    print(json.dumps(result, indent=1))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
