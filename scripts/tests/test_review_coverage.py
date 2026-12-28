"""Self-tests for review_coverage.py. They write only temporary files."""
from __future__ import annotations

import copy
import importlib.util
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "review_coverage.py"
SPEC = importlib.util.spec_from_file_location("review_coverage", SCRIPT)
assert SPEC and SPEC.loader
review_coverage = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(review_coverage)

PLAN = {"files": [{"path": "src/a.py", "status": "modified", "pages": []},
                  {"path": "src/b.sql", "status": "added", "pages": []}]}
REPORT = {
    "files": [{"path": "src/a.py", "status": "modified", "state": "reviewed"},
              {"path": "src/b.sql", "status": "added", "state": "skipped", "reason": "diff would not load"}],
    "findings": [{"path": "src/a.py", "content": "None reaches len()", "start_line": 4, "end_line": 6,
                  "category": "bug", "severity": "high", "confidence": 8}],
    "summary": {"total_files": 2, "reviewed_files": 1, "skipped_files": 1, "coverage_rate": 0.5},
}


def codes(report, plan=PLAN):
    return sorted(problem["code"] for problem in review_coverage.check(plan, report)[0])


class Coverage(unittest.TestCase):
    def test_complete_record_passes(self):
        self.assertEqual(codes(REPORT), [])

    def test_every_block_needs_behavior_and_traced(self):
        plan = copy.deepcopy(PLAN)
        plan["require_blocks"] = True
        plan["files"][0]["blocks"] = ["4-9", "old:30-31"]
        report = copy.deepcopy(REPORT)
        self.assertEqual(codes(report, plan), ["unchecked_block", "unchecked_block"])
        tried = [{"question": "edge-values", "case": "an empty list", "outcome": "returns None", "verdict": "holds"},
                 {"question": "error-path", "case": "read() raises OSError", "outcome": "the retry is skipped",
                  "verdict": "finding"}]
        report["files"][0]["blocks"] = {
            "4-9": {"behavior": "now returns None on empty input", "traced": " ", "tried": tried},
            "old:30-31": {"behavior": "the retry is gone", "traced": "load(): no caller retries", "tried": tried}}
        self.assertEqual(codes(report, plan), ["unchecked_block"])
        report["files"][0]["blocks"]["4-9"]["traced"] = "parse() and its two callers; the error path returns early"
        self.assertEqual(codes(report, plan), [])
        plan["require_blocks"] = False
        self.assertEqual(codes(REPORT, plan), [])

    def test_every_block_is_attacked_with_two_questions(self):
        plan = copy.deepcopy(PLAN)
        plan["require_blocks"] = True
        plan["files"][0]["blocks"] = ["4-9"]
        good = {"question": "timeout", "case": "the reply arrives after 30 s", "outcome": "the job is kept",
                "verdict": "pending"}
        cases = {
            "missing": None,
            "one case": [good],
            "same question twice": [good, dict(good, case="after 31 s")],
            "unknown question": [good, dict(good, question="vibes")],
            "no outcome": [good, dict(good, question="repetition", outcome="")],
            "bad verdict": [good, dict(good, question="repetition", verdict="fine")],
        }
        for label, tried in cases.items():
            report = copy.deepcopy(REPORT)
            report["files"][0]["blocks"] = {"4-9": {"behavior": "b", "traced": "t", "tried": tried}}
            self.assertEqual(codes(report, plan), ["untried_block"], label)
        report["files"][0]["blocks"]["4-9"]["tried"] = [good, dict(good, question="repetition")]
        self.assertEqual(codes(report, plan), [])

    def test_missing_duplicate_and_unknown_files(self):
        report = copy.deepcopy(REPORT)
        report["files"] = [report["files"][0], report["files"][0], {"path": "x.go", "status": "added", "state": "reviewed"}]
        self.assertIn("missing_file", codes(report))
        self.assertIn("duplicate_file", codes(report))
        self.assertIn("unknown_file", codes(report))

    def test_skipped_needs_a_reason_and_states_are_checked(self):
        report = copy.deepcopy(REPORT)
        del report["files"][1]["reason"]
        report["files"][0]["state"] = "done"
        self.assertIn("skipped_without_reason", codes(report))
        self.assertIn("bad_state", codes(report))

    def test_findings_must_sit_on_reviewed_files_with_valid_fields(self):
        report = copy.deepcopy(REPORT)
        report["findings"] = [
            {"path": "src/b.sql", "content": "x"},
            {"path": "nope.c", "content": "x"},
            {"path": "src/a.py", "content": "", "start_line": 9, "end_line": 3, "category": "typo",
             "severity": "urgent", "confidence": 11, "improved_code": "y"},
            {"path": "src/a.py", "content": "x", "existing_code": "\n".join(["line"] * 11), "improved_code": "y"},
        ]
        found = codes(report)
        for code in ("finding_not_reviewed", "finding_unknown_path", "missing_content", "bad_line_range",
                     "bad_category", "bad_severity", "bad_confidence", "improved_without_existing",
                     "existing_code_too_long"):
            self.assertIn(code, found)

    def test_summary_must_match_the_record(self):
        report = copy.deepcopy(REPORT)
        report["summary"] = {"total_files": 2, "reviewed_files": 2, "skipped_files": 0, "coverage_rate": 1.0}
        self.assertEqual(codes(report).count("summary_mismatch"), 3)

    def test_strict_schema_versions(self):
        for version in (True, False, 1.0, 2.0, 0, 3, None, "1"):
            with self.assertRaises(ValueError):
                review_coverage.validate(dict(PLAN, schema_version=version), REPORT, None, {})
            with self.assertRaises(ValueError):
                review_coverage.validate(PLAN, dict(REPORT, schema_version=version), None, {})
        self.assertTrue(review_coverage.validate(PLAN, REPORT, None, {})["ok"])

    def test_command_line_exit_codes(self):
        with tempfile.TemporaryDirectory() as folder:
            plan, good, bad, broken = (Path(folder) / name for name in ("plan.json", "good.json", "bad.json", "broken.json"))
            plan.write_text(json.dumps(PLAN), encoding="utf-8")
            good.write_text(json.dumps(REPORT), encoding="utf-8")
            bad.write_text(json.dumps({**REPORT, "files": []}), encoding="utf-8")
            broken.write_text("{not json", encoding="utf-8")
            with redirect_stdout(io.StringIO()):
                self.assertEqual(review_coverage.main(["--plan", str(plan), "--report", str(good)]), 0)
                self.assertEqual(review_coverage.main(["--plan", str(plan), "--report", str(bad)]), 1)
                self.assertEqual(review_coverage.main(["--plan", str(plan), "--report", str(broken)]), 2)


if __name__ == "__main__":
    unittest.main()
