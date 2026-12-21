"""Self-tests for the large-file diff fallback and the per-page review notes. They write nothing."""
import sys
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))
import review_coverage  # noqa: E402
import review_plan  # noqa: E402

PAGE = "references/cross-cutting-checks/state-and-data-integrity.md"


class LargeFileFallback(unittest.TestCase):
    def test_hunks_give_changed_and_removed_lines(self):
        old = ["a", "b", "c", "d"]
        new = ["a", "B", "c", "d", "e"]
        patch = b"diff --git a/x b/x\n--- a/x\n+++ b/x\n@@ -2 +2 @@\n-b\n+B\n@@ -4,0 +5 @@\n+e\n"
        changes, spans = review_plan.hunk_delta(patch, old, new)
        self.assertEqual(spans, [[2, 2], [5, 5]])
        self.assertIn(("old", 2, "b"), changes)
        self.assertIn(("new", 5, "e"), changes)

    def test_a_patch_that_does_not_rebuild_the_new_text_is_refused(self):
        # No hunks, as from a filter or a -diff attribute, while the texts differ.
        self.assertIsNone(review_plan.hunk_delta(b"", ["a", "b"], ["a", "c"]))
        # A hunk that leaves a different line untouched elsewhere.
        self.assertIsNone(review_plan.hunk_delta(b"@@ -1 +1 @@\n-a\n+A\n", ["a", "b"], ["A", "c"]))
        self.assertEqual(review_plan.hunk_delta(b"", ["a"], ["a"]), ([], []))

    def test_fallback_diff_treats_files_as_text(self):
        calls = []
        original = review_plan.git
        review_plan.git = lambda repo, *args: calls.append(args) or b""
        try:
            review_plan.git_delta(Path("."), "a" * 40, None, {"path": "big.c"}, ["a"], ["a"])
        finally:
            review_plan.git = original
        self.assertIn("--text", calls[0])

    def test_a_line_that_disagrees_with_the_read_bytes_is_refused(self):
        self.assertIsNone(review_plan.hunk_delta(b"@@ -1 +1 @@\n-x\n+y\n", ["a"], ["y"]))

    def test_capped_comparison_falls_back_to_git(self):
        calls = []

        def fake_git(repo, *args):
            calls.append(args)
            return b"@@ -1 +1 @@\n-a\n+A\n"
        original = review_plan.git
        review_plan.git = fake_git
        try:
            result = review_plan.git_delta(Path("."), "a" * 40, "b" * 40, {"path": "big.c"}, ["a"], ["A"])
        finally:
            review_plan.git = original
        self.assertEqual(result[1], [[1, 1]])
        self.assertIn(f"{'a' * 40}:big.c", calls[0])
        self.assertIn("-U0", calls[0])


class PageNotes(unittest.TestCase):
    PLAN = {"require_checked": True, "files": [{"path": "src/a.c", "status": "modified", "pages": [PAGE]}]}

    def codes(self, entry):
        report = {"files": [entry], "findings": [], "summary": {"total_files": 1, "reviewed_files": 1,
                                                                "skipped_files": 0, "coverage_rate": 1}}
        return [p["code"] for p in review_coverage.check(self.PLAN, report)[0]]

    def test_reviewed_file_without_a_note_is_refused(self):
        self.assertIn("unchecked_page", self.codes({"path": "src/a.c", "status": "modified", "state": "reviewed"}))

    def test_empty_note_is_refused(self):
        entry = {"path": "src/a.c", "status": "modified", "state": "reviewed", "checked": {PAGE: " "}}
        self.assertIn("unchecked_page", self.codes(entry))

    def test_note_for_every_page_passes(self):
        entry = {"path": "src/a.c", "status": "modified", "state": "reviewed",
                 "checked": {PAGE: "load failure blocks saves at a.c:40; no shared buffers"}}
        self.assertNotIn("unchecked_page", self.codes(entry))

    def test_skipped_file_needs_no_notes(self):
        entry = {"path": "src/a.c", "status": "modified", "state": "skipped", "reason": "binary"}
        self.assertNotIn("unchecked_page", self.codes(entry))


if __name__ == "__main__":
    unittest.main()
