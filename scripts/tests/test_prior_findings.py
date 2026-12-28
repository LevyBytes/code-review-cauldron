"""Synthetic review threads and patches for following up on earlier findings."""
import json
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import prior_findings as prior


def thread(ident, path, start, end, commit="c" * 40, side="RIGHT", body="<!-- x -->Null **check** missing"):
    return {"id": ident, "isResolved": False, "isOutdated": False, "path": path, "diffSide": side, "line": end,
            "startLine": start, "originalLine": end, "originalStartLine": start,
            "comments": {"nodes": [{"url": f"https://x/{ident}", "body": body, "author": {"login": "bot"},
                                    "originalCommit": {"oid": commit}}]}}


def page(nodes, more=False, cursor=None):
    return json.dumps({"data": {"repository": {"pullRequest": {
        "baseRefOid": "b" * 40, "headRefOid": "h" * 40,
        "reviewThreads": {"pageInfo": {"hasNextPage": more, "endCursor": cursor}, "nodes": nodes}}}}}).encode()


class Fetch(unittest.TestCase):
    def test_pages_and_records(self):
        calls = []

        def gh(args):
            calls.append(args)
            return page([thread("T1", "a.c", None, 5)], True, "Y") if len(calls) == 1 else \
                page([thread("T2", "b.c", 3, 4, side="LEFT")])
        record = prior.fetch("owner/repo", 7, gh)
        self.assertEqual([f["id"] for f in record["findings"]], ["T1", "T2"])
        self.assertEqual(record["findings"][0]["lines"], [5, 5])
        self.assertEqual(record["findings"][1]["lines"], [3, 4])
        self.assertEqual(record["findings"][0]["claim"], "Null **check** missing")
        self.assertIn("after=Y", calls[1])
        self.assertTrue(all(c[:2] == ["api", "graphql"] for c in calls))
        self.assertIn("first: 50", prior.QUERY)

    def test_refusals(self):
        record = prior.fetch("owner/mutation-tests", 1, lambda args: page([]))
        self.assertEqual(record["repository"], "owner/mutation-tests")
        for slug in ("owner", "a/b/c", "-x/y", "o/r;rm"):
            with self.assertRaises(ValueError):
                prior.fetch(slug, 1, lambda a: b"")
        with self.assertRaises(ValueError):
            prior.run_gh(["api", "graphql", "-f", "query=mutation { x }"])
        with self.assertRaises(ValueError):
            prior.run_gh(["pr", "comment"])
        with self.assertRaises(ValueError):
            prior.run_gh(["api", "graphql", "-f", "query= subscription { x }"])

    def test_patches_are_read_as_text(self):
        self.assertIn("--text", prior.PATCH)

    def test_claims_drop_bot_markup_but_keep_code(self):
        body = ('<a href=""><img alt="P1" src="https://x/p1.svg" align="top"></a> **Bad arguments stop the server**\n\n'
                '<pre>\n<b><i>read_source()</i></b> joins the plan&#x27;s path\n</pre>\n\n'
                '[Dismiss ↗](https://app.example/d) | [View ↗](https://app.example/v)\n\n'
                '```java\nList<String> names = load();\n```')
        text = prior.claim(body)
        self.assertTrue(text.startswith("**Bad arguments stop the server**"), text)
        self.assertIn("read_source() joins the plan's path", text)
        self.assertIn("List<String> names = load();", text)
        for gone in ("<img", "<a ", "<pre>", "<b>", "Dismiss", "app.example", "\n\n\n"):
            self.assertNotIn(gone, text)

    def test_markdown_code_is_kept_as_written(self):
        body = ("The guard `if (x<a && y>b)` skips `Map<a, b>` entries; see &lt;b&gt;.\n\n"
                "```c\nif (i<a && j>b) { n = p<i> ? 1 : 0; }\n[x](y) | [z](w)\n&amp;\n```\n\n<b>Fix</b> the guard.")
        text = prior.claim(body)
        self.assertIn("The guard `if (x<a && y>b)` skips `Map<a, b>` entries; see <b>.", text)
        self.assertIn("```c\nif (i<a && j>b) { n = p<i> ? 1 : 0; }\n[x](y) | [z](w)\n&amp;\n```", text)
        self.assertTrue(text.endswith("Fix the guard."), text)
        self.assertEqual(prior.claim("a \0 b `c`\0000\0"), "a  b `c`0")

    def test_a_long_line_of_links_is_read_in_one_pass(self):
        links = "  ".join(["[a](b)"] * 400)
        started = time.perf_counter()
        self.assertEqual(prior.claim(links + " fixed in the next commit"), links + " fixed in the next commit")
        self.assertEqual(prior.claim("Real claim.\r\n\r\n" + links + " |\r\n"), "Real claim.")
        self.assertEqual(prior.claim("Real claim.\n\n[a](b) | [c](d)   [e](f)\n[g](h)"), "Real claim.")
        self.assertEqual(prior.claim("<a" * 30000), "<a" * (prior.CLAIM_LIMIT // 2))
        self.assertLess(time.perf_counter() - started, 5)


class Placement(unittest.TestCase):
    BASE, COMMIT, HEAD = "b" * 40, "c" * 40, "h" * 40
    OWN, MERGED, OLD = "1" * 40, "2" * 40, "3" * 40

    def setUp(self):
        prior._ranges.clear()

    def git_with(self, patches, missing=(), writers=None):
        def git(repo, *args):
            if args[0] == "rev-parse":
                if any(m in args[-1] for m in missing):
                    raise RuntimeError("missing")
                return b""
            if args[0] == "rev-list":
                return (self.OWN if "--first-parent" in args else f"{self.OWN}\n{self.MERGED}").encode()
            if args[0] == "blame":
                rows = [f"{sha} {n} {n} 1\nsummary work {sha[0]}\n\tcode" for n, sha in enumerate(writers or [self.OLD], 1)]
                return "\n".join(rows).encode()
            return patches.get((args[-4], args[-3], args[-1]), b"")
        return git

    def place(self, finding, patches=None, missing=(), writers=None):
        record = {"findings": [finding]}
        prior.provenance(Path("."), record, self.BASE, self.HEAD, self.git_with(patches or {}, missing, writers))
        return record["findings"][0]["facts"]

    def finding(self, start, end, side="RIGHT", path="a.c"):
        return {"id": "T", "path": path, "side": side, "commit": self.COMMIT, "lines": [start, end]}

    def test_origin_from_blame(self):
        self.assertEqual(self.place(self.finding(1, 2), writers=[self.OLD, self.OLD])["origin"], "inherited")
        facts = self.place(self.finding(1, 2), writers=[self.MERGED, self.OLD])
        self.assertEqual(facts["origin"], "merged_in")
        self.assertEqual(facts["introduced_by"], [{"commit": self.MERGED, "summary": "work 2"},
                                                  {"commit": self.OLD, "summary": "work 3"}])
        self.assertEqual(self.place(self.finding(1, 2), writers=[self.MERGED, self.OWN])["origin"], "in_change")

    def test_unchanged_with_shift_and_changed(self):
        patches = {(self.COMMIT, self.HEAD, "a.c"): b"@@ -3 +3,2 @@\n"}
        facts = self.place(self.finding(10, 12), patches)
        self.assertEqual((facts["since"], facts["head_lines"]), ("unchanged", [11, 13]))
        patches = {(self.COMMIT, self.HEAD, "a.c"): b"@@ -11,1 +11,0 @@\n"}
        self.assertEqual(self.place(self.finding(10, 12), patches)["since"], "changed")

    def test_insertion_inside_the_range_counts_as_a_change(self):
        patches = {(self.COMMIT, self.HEAD, "a.c"): b"@@ -10,0 +11,2 @@\n"}
        self.assertEqual(self.place(self.finding(10, 12), patches)["since"], "changed")
        self.assertEqual(self.place(self.finding(11, 12), patches)["since"], "unchanged")

    def test_removed_file_left_side_and_missing_commit(self):
        self.assertEqual(self.place(self.finding(1, 2), missing=(f"{self.HEAD}:a.c",))["since"], "file_removed")
        self.assertEqual(self.place(self.finding(1, 2, side="LEFT"))["origin"], "removed_side")
        facts = self.place(self.finding(1, 2), missing=(self.COMMIT,))
        self.assertEqual((facts["origin"], facts["since"]), ("unavailable", "unavailable"))


class Attribution(unittest.TestCase):
    def test_stacked_on_from_the_description(self):
        self.assertEqual(prior.stacked_on("**Stacked on #7757.** Also built on top of #12; see #99."), [12, 7757])
        self.assertEqual(prior.stacked_on("Fixes #5"), [])

    def test_commits_of_an_earlier_pull_request(self):
        mine, theirs, old = "a" * 40, "b" * 40, "c" * 40
        head7 = "7" * 40
        record = {"repository": "o/r", "pull_request": 20, "findings": [
            {"facts": {"origin": "in_change", "introduced_by": [{"commit": theirs, "summary": "x"}]}},
            {"facts": {"origin": "in_change", "introduced_by": [{"commit": theirs, "summary": "x"},
                                                                {"commit": mine, "summary": "y"}]}},
            {"facts": {"origin": "inherited", "introduced_by": [{"commit": old, "summary": "z"}]}}]}
        queries = []

        def gh(args):
            queries.append(args)
            return json.dumps({"data": {"repository": {"p7": {"headRefOid": head7}}}}).encode()

        def git(repo, *args):
            if args[:2] == ("merge-base", "--is-ancestor") and args[2] in (theirs, old) and args[3] == head7:
                return b""
            raise RuntimeError("not an ancestor")
        prior.attribute(record, Path("."), git, [7, 20], gh)
        first, second, third = (f["facts"] for f in record["findings"])
        self.assertEqual((first["origin"], first["pull_requests"]), ("earlier_pull_request", [7]))
        self.assertEqual(second["origin"], "in_change")
        self.assertEqual([w["pull_request"] for w in second["introduced_by"]], [7, None])
        self.assertEqual(third["origin"], "inherited")
        self.assertEqual(record["earlier_pull_requests"], {7: head7})
        self.assertEqual(len(queries), 1)
        self.assertNotIn("p20", queries[0][-1])
        self.assertEqual(prior.attribute({"repository": "o/r", "pull_request": 1, "findings": []},
                                         Path("."), git, [], gh)["earlier_pull_requests"], {})


class Verdicts(unittest.TestCase):
    def setUp(self):
        self.plan = {"plan_id": "p", "files": [{"path": "a.c", "changed": [[40, 45]]}]}
        self.prior = {"plan_id": "p", "findings": [
            {"id": "T1", "path": "a.c", "facts": {"origin": "earlier_pull_request", "since": "unchanged"}},
            {"id": "T2", "path": "b.c", "facts": {"origin": "in_change", "since": "changed"}}]}

    def problems(self, verdicts, prior_record=None):
        found = []
        prior.check(self.plan, prior_record or self.prior, {"prior": verdicts}, lambda code, d: found.append(code))
        return found

    def test_verdicts(self):
        ok = {"T1": {"verdict": "inherited", "note": "range unchanged since base", "evidence": ["diff base..head"]},
              "T2": {"verdict": "fixed", "note": "guard added", "evidence": ["b.c:12"]}}
        self.assertEqual(self.problems(ok), [])
        self.assertEqual(self.problems({"T1": ok["T1"]}), ["unchecked_prior"])
        self.assertEqual(self.problems(dict(ok, T2=dict(ok["T2"], verdict="maybe"))), ["bad_prior_verdict"])
        self.assertEqual(self.problems(dict(ok, T2=dict(ok["T2"], evidence=[" "]))), ["prior_without_evidence"])
        self.assertEqual(self.problems(dict(ok, T2=dict(ok["T2"], verdict="inherited_reachable"))),
                         ["prior_not_inherited"])

    def test_fixed_on_unchanged_lines_needs_a_changed_line(self):
        fixed = {"verdict": "fixed", "note": "caller now checks", "evidence": ["a.c:41"]}
        base = {"T2": {"verdict": "open", "note": "still there", "evidence": ["b.c:3"]}}
        self.assertEqual(self.problems(dict(base, T1=fixed)), ["prior_fix_not_shown"])
        self.assertEqual(self.problems(dict(base, T1=dict(fixed, fixed_at="a.c:30"))), ["prior_fix_not_shown"])
        self.assertEqual(self.problems(dict(base, T1=dict(fixed, fixed_at="a.c:41"))), [])

    def test_prior_from_another_plan(self):
        self.assertEqual(self.problems({}, dict(self.prior, plan_id="other")), ["prior_mismatch"])


if __name__ == "__main__":
    unittest.main()
