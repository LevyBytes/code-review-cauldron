"""Synthetic fixtures. Never run the reviewed code or mutate a repository."""
import copy
import io
from contextlib import redirect_stdout, redirect_stderr
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import review_coverage as coverage
import review_evidence as evidence
import review_history as history
import review_impact as impact
import review_merge as merge
import review_plan as planner
import review_risk as risk


def finding(key="bug", path="app.py"):
    return dict(id=key, path=path, category="bug", severity="high", content="wrong branch",
                start_line=2, end_line=2, behavior="returns one", evidence="branch is unconditional",
                existing_code="    return 1")


class Pipeline(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.repo = self.root / "repo"
        self.repo.mkdir()
        (self.repo / "app.py").write_text("def main():\n    return 1\n", encoding="utf-8")
        self.records = [dict(path="app.py", status="modified")]
        self.before = b"def main():\n    return 0\n"

    def plan(self, *args, mode="workspace"):
        options = planner.parse_args(["--repo", str(self.repo), "--mode", mode, *args])
        with patch.object(planner, "collect", return_value=({"mode": mode, "base": "a"*40}, self.records)), \
                patch.object(planner, "git", side_effect=lambda repo, cmd, op, spec:
                             str(len(self.before)).encode() if op == "-s" else self.before):
            return planner.build_plan(self.repo, options)

    def report(self, plan):
        tried = [{"question": "edge-values", "case": "an empty value", "outcome": "returns it", "verdict": "holds"},
                 {"question": "callers", "case": "the one caller passes None", "outcome": "returns None",
                  "verdict": "holds"}]
        blocks = {b: {"behavior": "returns the new value", "traced": "main and its one caller", "tried": tried}
                  for f in plan["files"] if f["path"] == "app.py" for b in f.get("blocks", [])}
        return dict(plan_id=plan["plan_id"], files=[dict(path="app.py", status="M", state="reviewed", checked={p: "checked against the change" for f in plan["files"] for p in f.get("pages", [])}, blocks=blocks)], findings=[finding()],
                    summary=dict(total_files=1, reviewed_files=1, skipped_files=0, coverage_rate=1),
                    dispositions=[dict(id=s["id"], state="harmless", evidence="checked consumer")
                                  for r in plan["risk_inventory"] for s in r["signals"]])

    def validate(self, plan, report):
        return coverage.validate(plan, report, str(self.repo), {})

    def test_inventory_before_exclusions_and_no_secret_reads(self):
        self.records.extend([dict(path="removed.py", status="deleted"),
                             dict(path="package-lock.json", status="modified"),
                             dict(path="secrets/db.m", status="added"),
                             dict(path="visible.m", old_path=".env", status="renamed")])
        with patch.object(evidence, "read", wraps=evidence.read) as read:
            plan = self.plan()
            self.assertEqual({c.args[2] for c in read.call_args_list}, {"app.py"})
        inventory = {r["path"]: r for r in plan["risk_inventory"]}
        self.assertEqual(set(inventory), {"app.py", "removed.py", "package-lock.json"})
        self.assertIn("deleted", inventory["removed.py"]["reason"])
        self.assertIn("lock file", inventory["package-lock.json"]["reason"])
        self.assertEqual(plan["groups"], [["app.py"]])
        report = self.report(plan)
        self.assertTrue(self.validate(plan, report)["ok"])
        report["dispositions"].pop()
        self.assertFalse(self.validate(plan, report)["ok"])

    def test_metadata_and_near_misses(self):
        for path in ("ci/.github/workflows/a.yml", "ops/Dockerfile", "x/CODEOWNERS", "app/uv.lock",
                     "x/prompts/a.md", "a/AGENTS.md", "a/main.tf", "x/requirements-dev.txt"):
            self.assertTrue(risk.inventory([dict(path=path, status="added")])[0]["signals"], path)
        for path in ("x/CODEOWNERS.md", "my.github/workflows/a.yml", "app/uv.lock.txt"):
            self.assertFalse(risk.inventory([dict(path=path, status="added")])[0]["signals"], path)
        row = risk.inventory([dict(path="new.py", old_path="old.py", status="renamed")])[0]
        self.assertEqual([s["kind"] for s in row["signals"]], ["renamed"])

    def test_direction_and_redaction(self):
        row = dict(path="app.toml", index=1, signals=[])
        risk.scan(row, [("old", 1, "DROP TABLE old"), ("new", 4, "ALTER TABLE t DROP COLUMN x"),
                        ("old", 2, "api_key = 'SENTINEL'"), ("new", 3, "cache.clear()")], [])
        self.assertEqual([s["kind"] for s in row["signals"]], ["sql", "auth", "default", "cache"])
        self.assertNotIn("SENTINEL", json.dumps(row))

    def test_removed_signatures(self):
        for ext, text in (("go", "func (x T) Run() {"), ("py", "async def f():"), ("js", "function f() {"),
                          ("ts", "const f = () => 1"), ("rs", "pub fn main() {")):
            row = dict(path="app."+ext, index=1, signals=[])
            risk.scan(row, [("old", 2, text), ("new", 2, text)], [])
            self.assertEqual([s["kind"] for s in row["signals"]], ["signature"])

    def test_patterns_are_bounded_literals(self):
        valid, skipped = risk.patterns(["", "x"*101, "a.*"] + ["x"]*14)
        self.assertEqual(skipped, [0, 1, 16])
        row = dict(path="x.py", index=1, signals=[])
        risk.scan(row, [("new", 1, "abc"), ("new", 2, "a.*")], valid)
        self.assertEqual([s["line"] for s in row["signals"]], [2])

    def test_evidence_and_revision(self):
        plan = self.plan()
        report = self.report(plan)
        self.assertTrue(self.validate(plan, report)["ok"])
        for change in (dict(start_line=3, end_line=3), dict(end_line=3), dict(existing_code="wrong"),
                       dict(behavior=""), dict(evidence=""), dict(path="../bad.py")):
            altered = copy.deepcopy(report)
            altered["findings"][0].update(change)
            self.assertFalse(self.validate(plan, altered)["ok"], change)
        (self.repo / "app.py").write_text("changed", encoding="utf-8")
        self.assertFalse(self.validate(plan, report)["ok"])

    def test_context_and_whole_file(self):
        plan = self.plan()
        report = self.report(plan)
        item = report["findings"][0]
        item.update(start_line=1, end_line=1, existing_code="def main():")
        self.assertFalse(self.validate(plan, report)["ok"])
        tree = self.plan(mode="tree")
        self.assertTrue(self.validate(tree, dict(report, plan_id=tree["plan_id"]))["ok"])
        item["dependency"] = dict(path="app.py", line=2, reason="enclosing function")
        self.assertTrue(self.validate(plan, report)["ok"])

    def test_replacement(self):
        plan = self.plan()
        report = self.report(plan)
        item = report["findings"][0]
        item.update(improved_code="    return 2")
        self.assertFalse(self.validate(plan, report)["ok"])
        item.update(fix_status="unverified", fix_evidence="requires separate behavior check")
        result = self.validate(plan, report)
        self.assertTrue(result["ok"])
        self.assertFalse(result["complete"])
        self.assertFalse(result["history"]["complete"])
        item["fix_status"] = "supported"
        self.assertTrue(self.validate(plan, report)["complete"])
        for status in ("parser_unavailable", "preexisting_syntax_error"):
            with patch.object(evidence, "replacement", return_value=status):
                result = self.validate(plan, report)
                self.assertTrue(result["ok"])
                self.assertFalse(result["complete"])
        for code in ("return 2", "    return )"):
            item.update(improved_code=code)
            self.assertFalse(self.validate(plan, report)["ok"])
        self.assertEqual(evidence.replacement("a.py", ["("], 0, 1, "pass"), "preexisting_syntax_error")
        self.assertEqual(evidence.replacement("a.js", ["a"], 0, 1, "b"), "parser_unavailable")

    def test_history(self):
        plan = self.plan()
        report = self.report(plan)
        report["coderabbit"] = [dict(id="bug", source="comment-1", evidence="same failure")]
        errors = []
        def step(old, expected, complete=True):
            result = history.reconcile(plan, report, old, complete, lambda *a: errors.append(a))
            self.assertEqual(result["items"]["bug"]["state"], expected)
            return result
        state = step({}, "new")
        report["findings"][0]["start_line"] = 12
        state = step(state, "open")
        report["findings"] = []
        state = step(state, "unverified")
        report["decisions"] = {"bug": dict(state="resolved", evidence="guard now precedes branch")}
        state = step(state, "resolved")
        report.pop("decisions")
        report["findings"] = [finding()]
        state = step(state, "reopened")
        report["findings"] = []
        report["decisions"] = {"bug": dict(state="dismissed", evidence="intended behavior")}
        state = step(state, "dismissed")
        self.assertEqual(state["items"]["bug"]["events"][0]["comments"][0]["source"], "comment-1")
        self.assertFalse(errors)
        report["decisions"]["bug"]["state"] = "resolved"
        step(state, "unverified", False)
        self.assertTrue(errors)

    def test_groups_and_tickets(self):
        plan = dict(groups=[["producer"], ["consumer"]])
        groups = [dict(group=i, state="reviewed", files=[dict(path=name, state="reviewed")], findings=[finding(path=name)],
                       tickets=[dict(ticket=t, conclusion="met", evidence=name)])
                  for i, name, t in [(1, "producer", "#12"), (2, "consumer", "https://github.com/a/b/issues/12")]]
        groups[1]["findings"][0]["severity"] = "critical"
        groups[0]["findings"].extend(finding(str(i), path="producer") for i in range(30))
        report = dict(project="a/b", groups=groups, interactions="consumer expects producer result")
        def run():
            errors = []
            result = merge.combine(plan, report, lambda code, detail: errors.append(code))
            return result, errors
        self.assertIn("unresolved_conflict", run()[1])
        report["reconciliations"] = {"finding:bug": "consumer makes failure critical"}
        result, errors = run()
        self.assertEqual(errors, [])
        self.assertEqual(len(result["findings"]), 31)
        self.assertEqual(len(result["findings"][0]["observations"]), 2)
        self.assertEqual(result["highest_severity"], "critical")
        self.assertEqual(len(result["tickets"]["a/b#12"]), 2)
        groups[1]["findings"][0]["path"] = "producer"
        self.assertIn("finding_outside_group", run()[1])
        groups[1]["findings"][0]["path"] = "consumer"
        report.pop("interactions")
        self.assertIn("missing_interaction_review", run()[1])
        for state in ("failed", "skipped"):
            groups[1]["state"] = state
            self.assertIn("incomplete_group", run()[1])
        groups.pop()
        self.assertIn("missing_group", run()[1])

    def test_conflicting_behavior_requires_reconciliation(self):
        plan = self.plan()
        report = self.report(plan)
        report["findings"].append(dict(finding(), behavior="raises TypeError"))
        result = self.validate(plan, report)
        self.assertIn("unresolved_conflict", [p["code"] for p in result["problems"]])
        report["reconciliations"] = {"finding:bug": "different input values"}
        self.assertTrue(self.validate(plan, report)["ok"])

    def test_empty_plan_checks_top_level_tickets(self):
        self.records = []
        plan = self.plan()
        report = dict(plan_id=plan["plan_id"], project="a/b", summary=dict(total_files=0, reviewed_files=0,
                      skipped_files=0, coverage_rate=1))
        self.assertTrue(self.validate(plan, report)["ok"])
        report["tickets"] = [dict(ticket="#2", conclusion="met", evidence="reviewed")]
        result = self.validate(plan, report)
        self.assertTrue(result["ok"])
        self.assertEqual(result["report"]["tickets"]["a/b#2"][0]["group"], None)
        report["tickets"][0]["evidence"] = ""
        result = self.validate(plan, report)
        self.assertEqual(result["problems"][0]["code"], "missing_ticket_evidence")
        report["tickets"] = [dict(ticket="#2", conclusion="met", evidence="a"),
                             dict(ticket="https://github.com/a/b/issues/2", conclusion="unmet", evidence="b")]
        self.assertIn("unresolved_conflict", [p["code"] for p in self.validate(plan, report)["problems"]])
        report["tickets"][1]["ticket"] += "#issuecomment-5"
        self.assertIn("unresolved_conflict", [p["code"] for p in self.validate(plan, report)["problems"]])
        report["tickets"][0]["ticket"] = "A/B#2"
        self.assertIn("unresolved_conflict", [p["code"] for p in self.validate(plan, report)["problems"]])
        self.assertEqual(merge.ticket_key("A/C#2", "a/b"), "a/c#2")
        self.assertEqual(merge.ticket_key("JIRA-7", "a/b"), "JIRA-7")
        report["tickets"].pop()
        report["groups"] = []
        self.assertTrue(self.validate(plan, report)["ok"])
        report["files"] = [dict(path="app.py", status="M", state="reviewed")]
        self.assertIn("mixed_submissions", [p["code"] for p in self.validate(plan, report)["problems"]])

    def test_snapshot_reviewed_file_needs_verified_source(self):
        plan = dict(snapshot="b"*40, files=[dict(path="app.py", status="modified", sha256="x"),
                                          dict(path="gone.py", status="modified")])
        report = dict(files=[dict(path="app.py", state="reviewed"), dict(path="gone.py", state="skipped")])
        errors = []
        evidence.verify(plan, report, self.repo, None, lambda path: False, lambda *a: errors.append(a))
        self.assertEqual(errors, [])
        report["files"][1]["state"] = "reviewed"
        evidence.verify(plan, report, self.repo, None, lambda path: False, lambda *a: errors.append(a))
        self.assertEqual(errors, [("stale_or_unavailable", "gone.py")])

    def test_clean_report_bound_to_source_and_revision(self):
        plan = self.plan()
        report = self.report(plan)
        report["findings"] = []
        self.assertTrue(self.validate(plan, report)["complete"])
        self.assertFalse(self.validate(dict(plan, base="b"*40), report)["ok"])
        (self.repo / "app.py").write_text("changed", encoding="utf-8")
        newer = self.plan()
        self.assertEqual(self.validate(newer, report)["problems"][0]["code"], "plan_mismatch")
        report.pop("plan_id")
        self.assertFalse(self.validate(newer, report)["ok"])

    def test_concurrent_history_has_one_successor(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        previous = self.root / "previous.json"
        previous.write_text("{}", encoding="utf-8")
        barrier = Barrier(2)
        def advance(key):
            result = {"history": {"previous_digest": evidence.digest({}), "items": {key: {}}}}
            barrier.wait(timeout=10)
            try:
                coverage.save_successor(previous, result)
                return result
            except ValueError as error:
                self.assertIn("already advanced", str(error))
                return None
        with ThreadPoolExecutor(max_workers=2) as pool:
            winners = [r for r in pool.map(advance, ("one", "two")) if r]
        self.assertEqual(len(winners), 1)
        self.assertEqual(json.loads(Path(winners[0]["history_file"]).read_bytes()), winners[0])
        self.assertEqual(previous.read_bytes(), b"{}")
        self.assertEqual(len(list(self.root.glob("review-*.json"))), 1)

    def test_graph_and_reuse(self):
        graph = self.root / "graph.json"
        graph.write_text("{}", encoding="utf-8")
        args = ("--graph", str(graph))
        self.assertEqual(self.plan(*args)["impact"]["state"], "unusable")
        graph.write_text(json.dumps({"dependencies": {"consumer.py": ["app.py"], "caller.py": ["consumer.py"]},
                                     "sensitive": ["app.py"]}), encoding="utf-8")
        for path in ("consumer.py", "caller.py"):
            (self.repo / path).write_text("pass", encoding="utf-8")
        plan = self.plan(*args)
        self.assertEqual(plan["impact"]["group_context"], [["caller.py", "consumer.py"]])
        self.assertEqual(plan["impact"]["paths"]["app.py"]["reach"], "shared")
        report = self.report(plan)
        report["findings"] = []
        state = self.validate(plan, report)["history"]
        self.assertEqual(history.reuse(plan, state), "unchanged")
        plan["base"] = "b"*40
        self.assertEqual(history.reuse(plan, state), "equivalent")
        self.assertEqual(history.reuse(plan, dict(state, complete=False)), "incomplete")
        self.assertEqual(history.reuse(plan, dict(state, items={"f": {"state": "open"}})), "unresolved")
        for opts in (("--skip-tests",), ("--context-key", "new")):
            self.assertEqual(history.reuse(self.plan(*args, *opts), state), "inputs_changed")
        (self.repo / "caller.py").write_text("changed", encoding="utf-8")
        self.assertEqual(history.reuse(self.plan(*args), state), "inputs_changed")

    def test_cli_round_trip_and_stale_clean_review(self):
        planfile, reportfile, previous = (self.root / name for name in ("plan", "report", "history"))
        secret = self.repo / "secrets"
        secret.mkdir()
        (secret / "test.m").write_text("PROTECTED_VALUE", encoding="utf-8")
        args = ["--repo", str(self.repo)]
        output, errors = io.StringIO(), io.StringIO()
        for extra in ([], ["--previous", str(previous)]):
            with patch.object(planner, "git", side_effect=planner.GitError("plain folder")), \
                    patch.object(planner, "inside_checkout", return_value=False), \
                    redirect_stdout(output), redirect_stderr(errors):
                self.assertEqual(planner.main(args + ["--mode", "tree", "--out", str(planfile)] + extra), 0)
            plan = json.loads(planfile.read_text(encoding="utf-8"))
            report = self.report(plan)
            report["files"][0]["status"] = "existing"
            report["findings"] = []
            reportfile.write_text(json.dumps(report), encoding="utf-8")
            command = args + ["--plan", str(planfile), "--report", str(reportfile)] + extra
            if extra:
                with redirect_stdout(io.StringIO()) as checked:
                    self.assertEqual(coverage.main(command + ["--check-only"]), 0)
                self.assertIn("history", json.loads(checked.getvalue()))
                self.assertNotIn("history_file", json.loads(checked.getvalue()))
                self.assertEqual(list(self.root.glob("review-*.json")), [])
            result = io.StringIO()
            with redirect_stdout(result), redirect_stderr(errors):
                self.assertEqual(coverage.main(command), 0, result.getvalue())
            if not extra:
                previous.write_text(result.getvalue(), encoding="utf-8")
            else:
                successor = Path(json.loads(result.getvalue())["history_file"])
                saved = successor.read_bytes()
                self.assertEqual(json.loads(saved), json.loads(result.getvalue()))
                with redirect_stdout(io.StringIO()) as retry:
                    self.assertEqual(coverage.main(command), 2)
                self.assertIn("already advanced", retry.getvalue())
                self.assertEqual(successor.read_bytes(), saved)
            for text in (json.dumps(plan), result.getvalue(), output.getvalue(), errors.getvalue()):
                self.assertNotIn("PROTECTED_VALUE", text)
        (self.repo / "app.py").write_text("changed", encoding="utf-8")
        with redirect_stdout(output):
            self.assertEqual(coverage.main(command[:-2]), 2)
            self.assertEqual(coverage.main(command + ["--check-only"]), 1)
        with redirect_stdout(io.StringIO()) as stale:
            self.assertEqual(coverage.main(command), 2)
        self.assertIn(str(successor), json.loads(stale.getvalue())["error"])
        self.assertEqual(successor.read_bytes(), saved)

    def test_pinned_range_and_commit(self):
        def git(repo, command, *args):
            if command == "rev-parse":
                if args == ("--show-prefix",):
                    return b"\n"
                return b"a"*40 if args[-1].endswith("^1") else b"b"*40
            if command == "merge-base":
                return b"a"*40
            if command == "diff":
                self.assertEqual(args[-3:-1], ("a"*40, "b"*40))
                return b"M\0app.py\0"
            if command == "cat-file":
                data = self.before if args[-1].startswith("a") else (repo / "app.py").read_bytes()
                return str(len(data)).encode() if args[0] == "-s" else data
            self.fail(command)
        with patch.object(planner, "git", side_effect=git):
            for args in (["range", "--from", "main"], ["commit", "--commit", "HEAD"]):
                options = planner.parse_args(["--repo", str(self.repo), "--mode", *args])
                plan = planner.build_plan(self.repo, options)
                self.assertEqual(plan["snapshot"], "b"*40)
                self.assertTrue(self.validate(plan, self.report(plan))["ok"])

    def test_rule_fingerprint_and_added_alias(self):
        self.records[0]["status"] = "added"
        plan = self.plan()
        report = self.report(plan)
        report["files"][0]["status"] = "A"
        self.assertTrue(self.validate(plan, report)["ok"])
        report["files"][0]["status"] = "invalid"
        self.assertFalse(self.validate(plan, report)["ok"])
        self.assertNotEqual(history.fingerprint(plan, [], {"rule": 1}), history.fingerprint(plan, [], {"rule": 2}))
        (self.repo / "app.py").write_text("changed", encoding="utf-8")
        self.assertNotEqual(plan["fingerprint"], self.plan()["fingerprint"])

    def test_deleted_lines_and_graph_reach(self):
        self.before = b"def main():\n    guard()\n    return 1\n"
        plan = self.plan()
        report = self.report(plan)
        report["findings"][0]["dependency"] = dict(path="app.py", side="old", line=2, reason="guard removed")
        self.assertTrue(self.validate(plan, report)["ok"])
        graph = self.root / "graph.json"
        nodes = {"private": [], "ui": ["validator", "config"], "api": ["validator", "schema"],
                 "agent": ["router"], "config": ["schema"], "router": ["config"]}
        graph.write_text(json.dumps(dict(dependencies=nodes, sensitive=["router", "schema"])), encoding="utf-8")
        paths = ["private", "validator", "config", "schema", "router"]
        result = impact.impact(graph, [paths], paths, lambda p: False, lambda p: b"")
        self.assertEqual(result["paths"]["private"]["reach"], "local")
        self.assertEqual(result["paths"]["validator"]["reach"], "shared")
        self.assertEqual(result["paths"]["router"]["dependencies"], ["config", "schema"])
        self.assertTrue(result["paths"]["schema"]["sensitive"])
