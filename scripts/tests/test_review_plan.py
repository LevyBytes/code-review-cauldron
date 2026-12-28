"""Self-tests for review_plan.py. They create no Git repository and run no Git command that changes anything."""
from __future__ import annotations

import importlib.util
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "review_plan.py"
SPEC = importlib.util.spec_from_file_location("review_plan", SCRIPT)
assert SPEC and SPEC.loader
review_plan = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(review_plan)
SKILL = SCRIPT.parents[1]


def options(include_tests=False, exclude=(), heads=None):
    heads = heads or {}
    return SimpleNamespace(include_tests=include_tests, exclude=list(exclude), read_head=lambda path: heads.get(path, ""))


class Globs(unittest.TestCase):
    def test_double_star_crosses_folders_and_single_star_does_not(self):
        self.assertTrue(review_plan.glob_match("**/*_test.go", "a/b/c_test.go"))
        self.assertTrue(review_plan.glob_match("**/*_test.go", "c_test.go"))
        self.assertFalse(review_plan.glob_match("*_test.go", "pkg/c_test.go"))
        self.assertTrue(review_plan.glob_match("**/src/test/java/**/*.java", "src/test/java/A.java"))

    def test_anchored_and_trailing_patterns(self):
        self.assertTrue(review_plan.glob_match("lib/**/*.sol", "lib/token.sol"))
        self.assertFalse(review_plan.glob_match("lib/**/*.sol", "contracts/lib/token.sol"))
        self.assertTrue(review_plan.glob_match("**/.ssh/**", ".ssh/config"))
        self.assertTrue(review_plan.glob_match("**/.ssh/**", "home/.ssh"))

    def test_braces_and_case(self):
        self.assertEqual(review_plan.expand_braces("a{b,c{d,e}}f"), ["abf", "acdf", "acef"])
        self.assertEqual(review_plan.expand_braces("a{b"), ["a{b"])
        self.assertTrue(review_plan.glob_match("**/*{mapper,dao}*.xml", "res/UserMapper.XML"))
        self.assertTrue(review_plan.glob_match(".github/workflows/**/*.{yaml,yml}", ".github/workflows/ci.yml"))


class Classification(unittest.TestCase):
    def setUp(self):
        self.config = {"rule_map": json.loads(review_plan.RULE_MAP.read_text(encoding="utf-8")),
                       "exclusions": json.loads(review_plan.EXCLUSIONS.read_text(encoding="utf-8"))}

    def verdict(self, path, status="modified", **kwargs):
        return review_plan.classify(path, status, self.config, options(**kwargs))

    def test_secret_paths_come_first(self):
        for path in (".env", "config/.env.production", "home/.ssh/known_hosts", "deploy/id_ed25519", "secrets/api.txt"):
            self.assertEqual(self.verdict(path), ("excluded", "secret path; never opened"), path)
        self.assertEqual(self.verdict(".env.example")[1], "not a reviewable file type")

    def test_tests_are_left_out_unless_included(self):
        self.assertEqual(self.verdict("pkg/app_test.go"), ("excluded", "test code or fixture"))
        self.assertEqual(self.verdict("pkg/app_test.go", include_tests=True),
                         ("review", ["references/application-languages/go.md", "references/language-traps/go.md", "references/cross-cutting-checks/state-and-data-integrity.md"]))

    def test_a_change_reviews_its_tests_unless_skipped(self):
        for mode, extra, expected in (("commit", ["--commit", "HEAD"], True), ("tree", [], False),
                                      ("workspace", ["--skip-tests"], False), ("tree", ["--include-tests"], True)):
            options = review_plan.parse_args(["--repo", ".", "--mode", mode, *extra])
            self.assertEqual(options.include_tests, expected, (mode, extra))
        with self.assertRaises(SystemExit), redirect_stderr(io.StringIO()):
            review_plan.parse_args(["--repo", ".", "--include-tests", "--skip-tests"])

    def test_changed_lines_become_blocks(self):
        self.assertEqual(review_plan.blocks([[3, 3], [8, 9], [20, 20], [31, 40]], []), ["3-9", "20-20", "31-40"])
        self.assertEqual(review_plan.blocks([], [[5, 6], [12, 12]]), ["old:5-12"])
        self.assertEqual(review_plan.blocks([], []), [])

    def test_other_exclusion_groups_and_types(self):
        self.assertEqual(self.verdict("web/node_modules/x/index.js")[1], "dependency or vendored code")
        self.assertEqual(self.verdict("api/user.pb.go")[1], "generated code")
        self.assertEqual(self.verdict("package-lock.json")[1], "lock file or minified asset")
        self.assertEqual(self.verdict("app/dist/main.js")[1], "build output or cache")
        self.assertEqual(self.verdict("logo.png")[1], "not a reviewable file type")
        self.assertEqual(self.verdict("docs/a.md")[1], "not a reviewable file type")
        self.assertEqual(self.verdict("src/a.py", exclude=["src/**"])[1], "excluded by --exclude")
        self.assertEqual(self.verdict("src/a.py", status="deleted")[1], "deleted; the old side is context only")

    def test_rule_pages_and_default(self):
        self.assertEqual(self.verdict("src/main.rs")[1], ["references/systems-languages/rust.md",
                                                          "references/cross-cutting-checks/state-and-data-integrity.md"])
        self.assertEqual(self.verdict("Gemfile")[1], ["references/application-languages/ruby.md",
                                                      "references/language-traps/ruby.md", "references/cross-cutting-checks/state-and-data-integrity.md"])
        self.assertEqual(self.verdict(".github/workflows/ci.yml")[1], ["references/infrastructure-and-ci/github-workflows.md"])
        self.assertEqual(self.verdict("config/app.yml")[1], ["references/data-and-schemas/yaml.md"])
        self.assertEqual(self.verdict("web/package.json")[1], ["references/build-manifests/package-json.md"])
        self.assertEqual(self.verdict("po/messages.pot")[1], ["references/localization/pot.md"])
        self.assertEqual(self.verdict("src/util.h")[1], ["references/general-checks.md",
                                                         "references/cross-cutting-checks/state-and-data-integrity.md"])
        self.assertEqual(len(self.verdict("ios/View.swift")[1]), 3)
        self.assertEqual(len(self.verdict("tools/defs.bzl")[1]), 3)

    def test_m_files_are_told_apart_by_their_first_line(self):
        heads = {"a/Thing.m": "\n// Copyright\n#import <Foundation/Foundation.h>\n", "b/solve.m": "% solver\nx = 1;\n"}
        objc = self.verdict("a/Thing.m", heads=heads)[1]
        matlab = self.verdict("b/solve.m", heads=heads)[1]
        self.assertIn("objective-c", objc[0])
        self.assertIn("matlab", matlab[0])

    def test_every_rule_page_exists_and_every_rule_area_page_is_mapped(self):
        rule_map = self.config["rule_map"]
        mapped = {page for rule in rule_map["rules"] for page in rule["pages"]} | set(rule_map["default"])
        for page in mapped:
            self.assertTrue((SKILL / page).is_file(), page)
        not_rules = {"workflow", "open-code-review-guidance", "open-code-review-agents",
                     "open-code-review-rule-layers", "pr-agent-guidance", "pr-agent-tools",
                     "review-method", "cross-cutting-checks"}
        areas = [p for p in (SKILL / "references").iterdir() if p.is_dir() and p.name not in not_rules]
        pages = {p.relative_to(SKILL).as_posix() for area in areas for p in area.glob("*.md") if p.name != "INDEX.md"}
        self.assertEqual(sorted(pages - mapped), [])


class Listing(unittest.TestCase):
    def test_name_status_parsing(self):
        data = b"M\0src/a.py\0R100\0old/b.go\0new/b.go\0D\0gone.c\0A\0src\\c.rs\0"
        records = review_plan.parse_name_status(data)
        self.assertEqual(records[0], {"path": "src/a.py", "status": "modified"})
        self.assertEqual(records[1], {"path": "new/b.go", "status": "renamed", "old_path": "old/b.go"})
        self.assertEqual(records[2]["status"], "deleted")
        self.assertEqual(records[3]["path"], r"src\c.rs")
        self.assertFalse(review_plan.evidence.safe(records[3]["path"]))
        self.assertEqual(review_plan.parse_paths(b"src\\c.rs\0", "added"), [records[3]])

    def test_folder_walk_prunes_excluded_and_secret_folders(self):
        config = {"rule_map": json.loads(review_plan.RULE_MAP.read_text(encoding="utf-8")),
                  "exclusions": json.loads(review_plan.EXCLUSIONS.read_text(encoding="utf-8"))}
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in ("src/app.py", "node_modules/pkg/index.js", ".ssh/id_rsa", "__tests__/a.js", "README.md"):
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                (root / name).write_text("x\n", encoding="utf-8")
            listed = {item["path"] for item in review_plan.walk_folder(root, config, options())}
        self.assertEqual(listed, {"src/app.py", "README.md"})

    def test_groups_hold_at_most_the_group_size(self):
        paths = [f"src/f{number:02d}.py" for number in range(12)] + ["lib/x.py"]
        groups = review_plan.group_files(paths, 10)
        self.assertEqual([len(group) for group in groups], [1, 10, 2])


def index_listing(tagged, mode=b"100644"):
    return b"".join(p[:2] + mode + b" " + b"f"*40 + b" 0\t" + p[2:] + b"\0"
                    for p in tagged.split(b"\0") if p)


class PlanningBoundaries(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name).resolve()
        self.config = {"exclusions": json.loads(review_plan.EXCLUSIONS.read_text(encoding="utf-8")),
                       "rule_map": json.loads(review_plan.RULE_MAP.read_text(encoding="utf-8"))}
        self.options = review_plan.parse_args(["--repo", str(self.repo)])
        self.options.read_head = lambda path: ""

    def test_graph_budget_counts_group_context(self):
        graph = self.repo / "graph.json"
        graph.write_text('{"dependencies":{"a":["b"],"b":["c"]}}', encoding="utf-8")
        def run(budget):
            with patch.object(review_plan.review_impact, "MAX_ENTRIES", budget):
                return review_plan.review_impact.impact(graph, [["a"], ["b"]], ["a", "b"],
                                                        lambda p: False, lambda p: b"")
        self.assertEqual(run(9)["state"], "available")
        for budget in (1, 4, 8):
            self.assertEqual(run(budget), {"state": "unusable"})

    def test_repeated_edges_and_dense_graph(self):
        graph = self.repo / "graph.json"
        def run(edges, budget):
            graph.write_text(json.dumps({"dependencies": edges}), encoding="utf-8")
            with patch.object(review_plan.review_impact, "MAX_ENTRIES", budget):
                return review_plan.review_impact.impact(graph, [["a"]], ["a"], lambda p: False, lambda p: b"")
        repeated = run({"a": ["b"] * 500}, 2)
        single = run({"a": ["b"]}, 2)
        self.assertEqual(repeated["state"], "available")
        for field in ("paths", "group_context"):
            self.assertEqual(repeated[field], single[field])
        dense = {name: list("bcde") for name in "abcde"}
        self.assertEqual(run(dense, 10), {"state": "unusable"})
        self.assertEqual(run(dense, 20)["group_context"], [list("bcde")])

    def test_workspace_retains_owner_metadata_without_reads(self):
        self.options.exclude = ["a.py", ".env"]
        (self.repo / "a.py").write_bytes(b"excluded")
        (self.repo / "b.py").write_bytes(b"pass\n")
        with patch.object(review_plan, "git") as git:
            listing = index_listing(b"H a.py\0H a.py\0H b.py\0H .env\0")
            git.side_effect = [b"\n", b"a"*40, listing, b"", b"", listing]
            with patch.object(review_plan.evidence, "read", wraps=review_plan.evidence.read) as read:
                plan = review_plan.build_plan(self.repo, self.options)
            self.assertEqual([call.args[2] for call in read.call_args_list], ["b.py"])
            self.assertEqual(git.call_args_list[-2].args[1], "ls-tree")
            self.assertNotIn("diff_args", plan)
            self.assertEqual(plan["groups"], [["b.py"]])
            self.assertEqual(plan["excluded"], [{"path": "a.py", "status": "tracked", "reason": "excluded by --exclude"}])
            self.assertEqual([r["path"] for r in plan["risk_inventory"]], ["a.py", "b.py"])
            self.assertEqual(plan["risk_inventory"][0]["reason"], "excluded by --exclude")

    def test_workspace_excludes_tracked_hardlink_before_diff_but_keeps_deletion(self):
        secret = self.repo / ".env"
        secret.write_bytes(b"sentinel")
        (self.repo / "alias.py").hardlink_to(secret)
        (self.repo / "safe.py").write_bytes(b"pass\n")
        def inventory(repo, command, *args):
            if command == "rev-parse":
                return b"\n" if args == ("--show-prefix",) else b"a"*40
            if command == "ls-files":
                return index_listing(b"H alias.py\0H gone.py\0H safe.py\0") if "--cached" in args else b""
            if command == "config":
                return b""
            self.assertEqual(command, "ls-tree")
            return b"100644 blob " + b"a"*40 + b"\tgone.py\0"
        with patch.object(review_plan, "git", side_effect=inventory), \
                patch.object(review_plan.evidence, "read", wraps=review_plan.evidence.read) as read:
            plan = review_plan.build_plan(self.repo, self.options)
        self.assertEqual([c.args[2] for c in read.call_args_list], ["safe.py"])
        self.assertEqual(plan["groups"], [["safe.py"]])
        excluded = {f["path"]: f for f in plan["excluded"]}
        self.assertEqual(excluded["gone.py"]["status"], "deleted")
        self.assertIn("unsafe local target", excluded["alias.py"]["reason"])
        self.assertEqual(plan["risk_inventory"][0]["reason"], excluded["alias.py"]["reason"])
        self.assertNotIn("sentinel", json.dumps(plan))

    def test_workspace_default_exclusions_precede_content_reads(self):
        (self.repo / "vendor").mkdir()
        (self.repo / "vendor/archive.bin").write_bytes(b"excluded")
        (self.repo / "test_app.py").write_bytes(b"pass\n")
        tracked = b"H vendor/archive.bin\0H vendor/gone.py\0H test_app.py\0"
        tree = b"".join(b"100644 blob " + b"a"*40 + b"\t" + p[2:] + b"\0"
                        for p in tracked.split(b"\0") if p)
        for include in (False, True):
            self.options.include_tests = include
            with patch.object(review_plan, "git", side_effect=[index_listing(tracked), b"", tree]), \
                    patch.object(review_plan.evidence, "verified_local_file",
                                 wraps=review_plan.evidence.verified_local_file) as opened:
                rows = review_plan.workspace_changes(self.repo, "HEAD", self.config, self.options)
            self.assertEqual([c.args[0].name for c in opened.call_args_list], ["test_app.py"] if include else [])
            self.assertEqual(rows[0]["status"], "modified" if include else "tracked")
            self.assertTrue(rows[1]["reason"])
            self.assertEqual(rows[2], {"path": "vendor/gone.py", "status": "deleted"})

    def test_sparse_omission_is_not_a_deletion(self):
        tracked = b"S sparse.py\0H removed.py\0S present.py\0"
        (self.repo / "present.py").write_bytes(b"updated")
        tree = b"".join(b"100644 blob " + b"a"*40 + b"\t" + p[2:] + b"\0"
                        for p in tracked.split(b"\0") if p)
        with patch.object(review_plan, "git") as git:
            git.side_effect = [b"\n", b"a"*40, index_listing(tracked), b"", tree, b"8", b"original",
                               index_listing(tracked)]
            plan = review_plan.build_plan(self.repo, self.options)
        self.assertIn("-t", git.call_args_list[2].args)
        self.assertEqual(plan["groups"], [["present.py"]])
        rows = {r["path"]: r for r in plan["risk_inventory"]}
        self.assertEqual(rows["removed.py"]["status"], "deleted")
        self.assertEqual(rows["sparse.py"]["status"], "tracked")
        self.assertIn("skip-worktree", rows["sparse.py"]["reason"])
        self.assertFalse(rows["sparse.py"]["signals"])

    def test_workspace_mode_evidence_and_filemode_policy(self):
        import hashlib
        target = self.repo / "tool.py"
        target.write_bytes(b"pass\n")
        oid = hashlib.sha1(b"blob 5\0pass\n", usedforsecurity=False).hexdigest().encode()
        current = "100755" if target.stat().st_mode & 0o100 else "100644"
        old = "100644" if current == "100755" else "100755"
        tree = old.encode() + b" blob " + oid + b"\ttool.py\0"
        def plan(policy):
            with patch.object(review_plan, "git") as git, \
                    patch.object(review_plan.api_contracts, "defined", return_value=set()):
                listing = index_listing(b"H tool.py\0", old.encode())
                blob = [] if policy == b"false\n" and target.read_bytes() == b"pass\n" else [b"5", b"pass\n"]
                git.side_effect = [b"\n", b"a"*40, listing, b"core.filemode\0", policy, tree, *blob, listing]
                result = review_plan.build_plan(self.repo, self.options)
                self.assertEqual(git.call_args_list[4].args[1:], ("config", "--bool", "--get", "core.filemode"))
                return result
        self.assertEqual(plan(b"false\n")["files"], [])
        result = plan(b"true\n")
        item = result["files"][0]
        self.assertEqual((item["old_mode"], item["new_mode"]), (old, current))
        self.assertEqual(item["changed"], [])
        self.assertEqual(item["sha256"], item["base_sha256"])
        self.assertEqual(result["risk_inventory"][0]["new_mode"], current)
        target.write_bytes(b"print(1)\n")
        for policy in (b"false", b"true"):
            item = plan(policy)["files"][0]
            self.assertTrue(item["changed"])
            self.assertEqual("old_mode" in item, policy == b"true")

    def test_index_failures_do_not_abort_other_file_checks(self):
        evidence = review_plan.evidence
        for name in ("tracked.py", "other.py"):
            (self.repo / name).write_bytes(b"pass")
        plan = {"files": [{"path": "tracked.py", "index_mode": "100644", "sha256": evidence.digest(b"pass")},
                          {"path": "other.py", "sha256": evidence.digest(b"stale")}]}
        report = {"files": [dict(path=f["path"], state="reviewed") for f in plan["files"]]}
        for response in (review_plan.GitError("index unavailable"), b"malformed\0"):
            errors = []
            with patch.object(review_plan, "git", side_effect=[response]):
                evidence.verify(plan, report, self.repo, review_plan.git, lambda p: False,
                                lambda code, path: errors.append((code, path)))
            self.assertCountEqual(errors, [("stale_or_unavailable", "tracked.py"),
                                           ("stale_or_unavailable", "other.py")])

    def test_index_changed_after_unchanged_file_was_omitted(self):
        import hashlib
        (self.repo / "same.py").write_bytes(b"pass")
        oid = hashlib.sha1(b"blob 4\0pass", usedforsecurity=False).hexdigest().encode()
        tree = b"100644 blob " + oid + b"\tsame.py\0"
        listing = index_listing(b"H same.py\0")
        for final in (listing, index_listing(b"H same.py\0", b"100755")):
            with patch.object(review_plan, "git", side_effect=[
                    b"\n", b"a"*40, listing, b"core.filemode\0", b"false", tree, final]):
                if final == listing:
                    self.assertEqual(review_plan.build_plan(self.repo, self.options)["files"], [])
                else:
                    with self.assertRaisesRegex(review_plan.GitError, "index changed"):
                        review_plan.build_plan(self.repo, self.options)

    def test_omitted_file_mode_rechecked_after_final_listing(self):
        import hashlib
        (self.repo / "same.py").write_bytes(b"pass")
        oid = hashlib.sha1(b"blob 4\0pass", usedforsecurity=False).hexdigest().encode()
        for old, new in (("100644", "100755"), ("100755", "100644"), ("100644", "100644")):
            tree = old.encode() + b" blob " + oid + b"\tsame.py\0"
            listing = index_listing(b"H same.py\0", old.encode())
            with patch.object(review_plan, "git", side_effect=[
                    b"\n", b"a"*40, listing, b"core.filemode\0", b"true", tree, listing]), \
                    patch.object(review_plan.evidence, "executable_mode", side_effect=[old, new]):
                if old == new:
                    plan = review_plan.build_plan(self.repo, self.options)
                    self.assertEqual(plan["files"], [])
                    self.assertNotIn("_omitted", plan)
                else:
                    with self.assertRaisesRegex(review_plan.GitError, "Workspace mode changed"):
                        review_plan.build_plan(self.repo, self.options)

    def test_omitted_content_rechecked_with_stable_index_and_mode(self):
        import hashlib
        target = self.repo / "same.py"
        target.write_bytes(b"pass")
        oid = hashlib.sha1(b"blob 4\0pass", usedforsecurity=False).hexdigest().encode()
        mode = review_plan.evidence.executable_mode(target.stat()).encode()
        tree = mode + b" blob " + oid + b"\tsame.py\0"
        listing = index_listing(b"H same.py\0", mode)
        for policy in (b"true", b"false"):
            target.write_bytes(b"pass")
            def responses():
                yield from (b"\n", b"a"*40, listing, b"core.filemode\0", policy, tree)
                target.write_bytes(b"None")
                yield listing
            with patch.object(review_plan, "git", side_effect=responses()):
                with self.assertRaisesRegex(review_plan.GitError, "Workspace content changed"):
                    review_plan.build_plan(self.repo, self.options)

    def test_untracked_mode_is_bound_to_read_and_rechecked(self):
        evidence = review_plan.evidence
        (self.repo / "tool.py").write_bytes(b"pass")
        report = {"files": [{"path": "tool.py", "state": "reviewed"}]}
        for policy in (b"true", b"false"):
            with patch.object(review_plan, "git", side_effect=[
                    b"\n", b"a"*40, b"? tool.py\0", b"core.filemode\0", policy, b"", b"? tool.py\0"]), \
                    patch.object(evidence, "executable_mode", return_value="100755"):
                plan = review_plan.build_plan(self.repo, self.options)
            expected = "100755" if policy == b"true" else None
            self.assertEqual(plan["files"][0].get("worktree_mode"), expected)
            self.assertEqual(plan["risk_inventory"][0].get("worktree_mode"), expected)
            errors = []
            with patch.object(evidence, "executable_mode", return_value="100644"):
                evidence.verify(plan, report, self.repo, review_plan.git, lambda p: False,
                                lambda code, path: errors.append(code))
            self.assertEqual(errors, ["stale_or_unavailable"] if expected else [])

    def test_over_limit_indexed_files_skip_content_without_false_modifications(self):
        from contextlib import contextmanager
        from unittest.mock import Mock
        evidence = review_plan.evidence
        for path in ("large.py", "added.py", "replaced.py"):
            (self.repo / path).touch()
        handle = Mock()
        @contextmanager
        def oversized(path):
            yield handle, SimpleNamespace(st_size=evidence.LIMIT + 1, st_mode=0o100644)
        listing = index_listing(b"H large.py\0H added.py\0H replaced.py\0")
        tree = b"100644 blob " + b"a"*40 + b"\tlarge.py\0"
        tree += b"120000 blob " + b"b"*40 + b"\treplaced.py\0"
        with patch.object(evidence, "verified_local_file", oversized), patch.object(
                review_plan, "git", side_effect=[b"\n", b"a"*40, listing, b"", tree, listing]):
            plan = review_plan.build_plan(self.repo, self.options)
        handle.read.assert_not_called()
        self.assertEqual(plan["groups"], [])
        self.assertEqual({f["path"]: f["status"] for f in plan["excluded"]},
                         {"large.py": "tracked", "added.py": "added", "replaced.py": "type-changed"})
        self.assertEqual(plan["risk_inventory"][-1]["status"], "type-changed")
        self.assertTrue(all("not compared" in f["reason"] for f in plan["excluded"]))

    def test_owner_exclusions_preserve_deletions_and_sparse_status(self):
        self.options.exclude = ["*.py"]
        (self.repo / "present.py").write_bytes(b"private")
        listing = index_listing(b"H present.py\0H gone.py\0S sparse.py\0")
        tree = b"".join(b"100644 blob " + b"a"*40 + b"\t" + name + b".py\0"
                        for name in (b"present", b"gone", b"sparse", b"staged"))
        with patch.object(review_plan, "git", side_effect=[listing, b"", tree]), \
                patch.object(review_plan.evidence, "verified_local_file") as opened:
            rows = review_plan.workspace_changes(self.repo, "HEAD", self.config, self.options)
        opened.assert_not_called()
        self.assertEqual({row["path"]: row["status"] for row in rows},
                         {"present.py": "tracked", "gone.py": "deleted", "staged.py": "deleted", "sparse.py": "tracked"})
        self.assertEqual({row["reason"] for row in rows}, {"excluded by --exclude"})

    def test_tree_conflict_paths_keep_spelling_once(self):
        self.options.mode = "tree"
        data = b"file.py\0file.py\0file.py\0File.py\0a\\b.py\0"
        with patch.object(review_plan, "git", side_effect=[b"\n", data]):
            _, rows = review_plan.collect(self.repo, self.options, self.config)
        self.assertEqual([r["path"] for r in rows], ["file.py", "File.py", r"a\b.py"])

    def test_staged_mode_and_freshness(self):
        import hashlib
        target = self.repo / "tool.py"
        target.write_bytes(b"pass\n")
        oid = hashlib.sha1(b"blob 5\0pass\n", usedforsecurity=False).hexdigest().encode()
        tree = b"100644 blob " + oid + b"\ttool.py\0"
        staged = index_listing(b"H tool.py\0", b"100755")
        with patch.object(review_plan, "git", side_effect=[
                b"\n", b"a"*40, staged, b"core.filemode\0", b"false", tree, b"5", b"pass\n", staged]):
            plan = review_plan.build_plan(self.repo, self.options)
        item = plan["files"][0]
        self.assertEqual((item["old_mode"], item["index_mode"], item["new_mode"]), ("100644", "100755", "100755"))
        self.assertEqual(item["changed"], [])
        self.assertNotIn("worktree_mode", item)
        report = {"files": [{"path": "tool.py", "state": "reviewed"}]}
        def problems(listing):
            errors = []
            review_plan.evidence.verify(plan, report, self.repo, lambda *args: listing, lambda p: False,
                                        lambda code, path: errors.append(code))
            return errors
        self.assertEqual(problems(staged), [])
        self.assertEqual(problems(index_listing(b"H tool.py\0")), ["stale_or_unavailable"])
        item["worktree_mode"] = "100644" if target.stat().st_mode & 0o100 else "100755"
        self.assertEqual(problems(staged), ["stale_or_unavailable"])

    def test_workspace_stale_collection_evidence(self):
        target = self.repo / "file.py"
        target.write_bytes(b"new\n")
        mode = review_plan.evidence.executable_mode(target.stat())
        for key, bad in (("_observed", review_plan.evidence.digest(b"old\n")),
                         ("worktree_mode", "100755" if mode == "100644" else "100644")):
            record = {"path": "file.py", "status": "added", key: bad}
            with patch.object(review_plan, "collect", return_value=({"mode": "workspace"}, [record])):
                plan = review_plan.build_plan(self.repo, self.options)
            self.assertTrue(plan["files"][0]["stale"])
            self.assertNotIn("sha256", plan["files"][0])
            self.assertEqual(plan["risk_inventory"][0]["signals"][0]["kind"], "unavailable")

    def test_graph_hashes_excluded_dependency_and_preserves_raw_digest(self):
        graph = self.repo / "graph.json"
        raw = {"dependencies": {"app.py": ["package-lock.json"]}, "sensitive": ["app.py", "app.py"]}
        graph.write_text(json.dumps(raw), encoding="utf-8")
        self.options.graph = str(graph)
        self.options.mode = "tree"
        work = self.repo / "work"
        work.mkdir()
        (work / "app.py").write_bytes(b"pass")
        lock = work / "package-lock.json"
        def plan():
            records = [{"path": p, "status": "existing"} for p in ("app.py", lock.name)]
            with patch.object(review_plan, "collect", return_value=({"mode": "tree"}, records)):
                return review_plan.build_plan(work, self.options)
        lock.write_bytes(b"first")
        first = plan()
        self.assertEqual(first["impact"]["graph"], review_plan.evidence.digest(raw))
        self.assertTrue(first["impact"]["paths"]["app.py"]["sensitive"])
        self.assertEqual(first["impact"]["dependency_hashes"], {lock.name: review_plan.evidence.digest(b"first")})
        lock.write_bytes(b"second")
        self.assertNotEqual(first["fingerprint"], plan()["fingerprint"])
        lock.unlink()
        self.assertEqual(plan()["impact"]["state"], "partial")

    def test_git_location_overrides_are_removed(self):
        overrides = {key: "alternate" for key in ("GIT_DIR", "GIT_COMMON_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE",
                     "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES")}
        with patch.dict(review_plan.os.environ, overrides), patch.object(review_plan.subprocess, "run",
                return_value=SimpleNamespace(returncode=0, stdout=b"")) as run:
            review_plan.git(self.repo, "ls-files")
            env = run.call_args.kwargs["env"]
            self.assertFalse(overrides.keys() & env.keys())
            self.assertEqual(env["GIT_NO_LAZY_FETCH"], "1")

    def test_pinned_blob_limit_before_content(self):
        for length in (5, review_plan.evidence.LIMIT + 1):
            with patch.object(review_plan, "git", side_effect=[str(length).encode(), b"pass\n"]) as git:
                def read():
                    return review_plan.evidence.read(self.repo, "a"*40, "a.py", git, lambda path: False)
                if length == 5:
                    self.assertEqual(read(), b"pass\n")
                else:
                    with self.assertRaises(ValueError):
                        read()
                    self.assertEqual(git.call_count, 1)
                self.assertEqual(git.call_args_list[0].args[1:3], ("cat-file", "-s"))

    def test_typescript_signature_extensions(self):
        for ext in ("ts", "tsx", "mts", "cts", "txt"):
            row = review_plan.risk.inventory([{"path": "lib." + ext, "status": "modified"}])[0]
            review_plan.risk.scan(row, [("old", 1, "export function check() {")], [])
            self.assertEqual([s["kind"] for s in row["signals"]], [] if ext == "txt" else ["signature"])

    def test_joint_listing_retains_untracked_and_absent_staged_addition(self):
        (self.repo / "new file.py").write_bytes(b"pass\n")
        listing = b"? new file.py\0" + index_listing(b"H staged.py\0")
        with patch.object(review_plan, "git", side_effect=[
                b"\n", b"a"*40, listing, b"", b"", listing]) as git:
            plan = review_plan.build_plan(self.repo, self.options)
        calls = [call.args for call in git.call_args_list if call.args[1] == "ls-files"]
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[0], calls[1])
        self.assertTrue({"--cached", "--stage", "--others", "--exclude-standard"} <= set(calls[0]))
        self.assertEqual(plan["groups"], [["new file.py"]])
        self.assertEqual(plan["files"][0]["status"], "untracked")
        self.assertEqual(plan["excluded"][0]["status"], "added")
        self.assertIn("absent", plan["excluded"][0]["reason"])
        self.assertEqual(plan["risk_inventory"][1]["status"], "added")

    def test_untracked_membership_change_requires_replan(self):
        with patch.object(review_plan, "git", side_effect=[
                b"\n", b"a"*40, b"", b"", b"", b"? new.py\0"]):
            with self.assertRaisesRegex(review_plan.GitError, "untracked paths changed"):
                review_plan.build_plan(self.repo, self.options)

    def test_workspace_compares_verified_handles_only(self):
        import hashlib
        for name in ("same.py", "edit.py", "swap.py"):
            (self.repo / name).write_bytes(b"pass\n")
        alias = self.repo / ".env"
        alias.write_bytes(b"private")
        oid = hashlib.sha1(b"blob 5\0pass\n", usedforsecurity=False).hexdigest().encode()
        tree = b"100644 blob " + oid + b"\tsame.py\0" + b"100644 blob " + b"b"*40 + b"\tedit.py\0"
        original_open = review_plan.os.open
        def swap(path, flags):
            if path.name == "swap.py":
                path.unlink()
                path.hardlink_to(alias)
            return original_open(path, flags)
        with patch.object(review_plan.os, "open", side_effect=swap), patch.object(review_plan, "git") as git:
            git.side_effect = [index_listing(b"H same.py\0H edit.py\0H swap.py\0"), b"", tree]
            records = review_plan.workspace_changes(self.repo, "HEAD", self.config, self.options)
            self.assertNotIn("diff", [call.args[1] for call in git.call_args_list])
        self.assertEqual((records[0]["path"], records[0]["status"]), ("edit.py", "modified"))
        self.assertEqual(records[1]["path"], "swap.py")
        self.assertIn("unsafe", records[1]["reason"])
        self.assertEqual(len(records), 2)

    def test_submodule_patch_cannot_inherit_inline_setting(self):
        for mode in ("range", "commit"):
            self.options.mode, self.options.commit, self.options.from_ref = mode, "HEAD", "main"
            with patch.object(review_plan, "git", side_effect=[b"\n", b"tip", b"base", b"M\0module.py\0"]):
                meta, _ = review_plan.collect(self.repo, self.options, self.config)
            self.assertIn("--submodule=short", meta["diff_args"][:-1])

    def test_directory_replacement_keeps_deletion_out_of_file_patch(self):
        for mode in ("commit", "range"):
            self.options.mode, self.options.commit, self.options.from_ref = mode, "HEAD", "main"
            with patch.object(review_plan, "git", side_effect=[
                    b"\n", b"b"*40, b"a"*40, b"A\0x.py\0D\0x.py/.env\0", b"5", b"pass\n"]) as git:
                plan = review_plan.build_plan(self.repo, self.options)
            self.assertEqual(plan["groups"], [["x.py"]])
            self.assertEqual(plan["excluded"][0]["path"], "x.py/.env")
            self.assertNotIn("--diff-filter=d", git.call_args_list[3].args)
            self.assertIn("--diff-filter=d", plan["diff_args"])
            self.assertIn("--no-renames", plan["diff_args"])
            self.assertEqual(git.call_args.args[-1], "b"*40 + ":x.py")

    def test_range_handoff_uses_literal_paths(self):
        self.options.mode, self.options.from_ref = "range", "main"
        with patch.object(review_plan, "git", side_effect=[b"\n", b"tip", b"base", b"M\0[a].py\0"]):
            meta, records = review_plan.collect(self.repo, self.options, self.config)
        self.assertEqual(meta["diff_args"][:2], ["--literal-pathspecs", "diff"])
        self.assertEqual(meta["diff_args"][-1], "--")
        self.assertEqual(records[0]["path"], "[a].py")

    def test_indirect_targets_do_not_reach_review_groups(self):
        source = self.repo / ".env"
        source.write_bytes(b"sentinel")
        alias = self.repo / "alias.py"
        alias.hardlink_to(source)
        (self.repo / "ordinary.py").write_bytes(b"\0")
        for mode, status in (("tree", "existing"), ("workspace", "untracked")):
            self.options.mode = mode
            records = [{"path": name, "status": status} for name in ("alias.py", "ordinary.py")]
            with patch.object(review_plan, "collect", return_value=({"mode": mode}, records)):
                plan = review_plan.build_plan(self.repo, self.options)
            self.assertEqual(plan["groups"], [["ordinary.py"]])
            self.assertIn("unsafe local target", plan["excluded"][0]["reason"])
            self.assertEqual(plan["risk_inventory"][0]["reason"], plan["excluded"][0]["reason"])
            self.assertEqual(plan["risk_inventory"][1]["signals"][0]["kind"], "unavailable")
            self.assertNotIn("sentinel", json.dumps(plan))

    def test_symlink_does_not_reach_manual_fallback(self):
        self.options.mode = "tree"
        records = [{"path": "linked.m", "status": "existing"}]
        (self.repo / "linked.m").write_bytes(b"#import <Foundation/Foundation.h>\n")
        with patch.object(review_plan, "collect", return_value=({"mode": "tree"}, records)), \
                patch.object(Path, "is_symlink", return_value=True):
            plan = review_plan.build_plan(self.repo, self.options)
        self.assertEqual(plan["groups"], [])
        self.assertIn("unsafe local target", plan["excluded"][0]["reason"])

    def test_git_environment_and_hash_only(self):
        with patch.object(review_plan.subprocess, "run", return_value=SimpleNamespace(
                returncode=0, stdout=b"f"*64+b"\n")) as run:
            self.assertEqual(review_plan.empty_tree(self.repo), "f"*64)
            self.assertEqual(run.call_args.args[0][-4:], ["hash-object", "-t", "tree", "--stdin"])
            self.assertEqual(run.call_args.kwargs["input"], b"")
            review_plan.git(self.repo, "show", "HEAD:a.py")
            self.assertEqual(run.call_args.kwargs["env"]["GIT_NO_LAZY_FETCH"], "1")
            with self.assertRaises(ValueError):
                review_plan.git(self.repo, "hash-object", "-w", "--stdin")

    def test_commit_comparison(self):
        self.options.mode, self.options.commit = "commit", "HEAD"
        missing = review_plan.GitError("unavailable")
        with patch.object(review_plan, "git") as git:
            git.side_effect = [b"\n", b"child", b"first", b"M\0a.py\0"]
            meta, files = review_plan.collect(self.repo, self.options, self.config)
            self.assertEqual(meta["diff_args"][:2], ["--literal-pathspecs", "diff"])
            self.assertEqual(meta["diff_args"][-3:], ["first", "child", "--"])
            self.assertIn("--find-renames=100%", git.call_args.args)
            self.assertEqual(files[0]["status"], "modified")
            git.side_effect = [b"\n", b"child", missing, b"tree t\nparent p\n\nmsg"]
            with self.assertRaisesRegex(review_plan.GitError, "parent unavailable"):
                review_plan.collect(self.repo, self.options, self.config)
            git.side_effect = [b"\n", b"root", missing, b"tree t\n\nparent text", b"e"*64, b""]
            meta, _ = review_plan.collect(self.repo, self.options, self.config)
            self.assertEqual(meta["parent"], "e"*64)

    def test_workspace_preflight(self):
        with patch.object(review_plan, "git") as git:
            for driver in (b"clean", b"process"):
                git.side_effect = [b"\n", b"base", index_listing(b"H x.py\0"), b"filter.x."+driver+b"\0", b"x.py\0filter\0x\0"]
                with self.assertRaisesRegex(review_plan.GitError, "conversion filter"):
                    review_plan.collect(self.repo, self.options, self.config)
                self.assertEqual(git.call_args.args[1], "check-attr")
            git.side_effect = [b"\n", review_plan.GitError(), b"e"*64, index_listing(b"H .env\0H x.py\0"),
                               b"filter.other.clean\0", b"x.py\0filter\0unspecified\0", b""]
            meta, records = review_plan.collect(self.repo, self.options, self.config)
            self.assertEqual(meta["base"], "e"*64)
            self.assertEqual(git.call_args_list[-1].args[1], "ls-tree")
            self.assertEqual([(r["path"], r["status"]) for r in records], [("x.py", "added")])

    def test_nested_repository_scope(self):
        with patch.object(review_plan, "git", return_value=b"src/\n"):
            for mode in ("workspace", "tree", "commit", "range"):
                self.options.mode = mode
                with self.assertRaisesRegex(review_plan.GitError, "worktree root"):
                    review_plan.collect(self.repo, self.options, self.config)

    def test_bom_preview(self):
        with patch.object(review_plan, "collect", return_value=({"mode": "tree"}, [
                {"path": "plain.m", "status": "existing"}, {"path": "bom.m", "status": "existing"}])):
            self.options.mode = "tree"
            for name, encoding in (("plain.m", "utf-8"), ("bom.m", "utf-8-sig")):
                (self.repo / name).write_text("#import <Foundation/Foundation.h>", encoding=encoding)
            files = review_plan.build_plan(self.repo, self.options)["files"]
            self.assertEqual(files[0]["pages"], files[1]["pages"])
            self.assertIn("objective-c", str(files[0]["pages"]))

    def test_output_entry_inside_repo_with_outside_target(self):
        out = self.repo / "plan.json"
        resolve = Path.resolve
        def resolve_target(path):
            return self.repo.parent / "outside.json" if path == out else resolve(path)
        with patch.object(Path, "resolve", resolve_target), patch.object(review_plan, "build_plan") as build:
            with redirect_stderr(io.StringIO()):
                self.assertEqual(review_plan.main(["--repo", str(self.repo), "--out", str(out)]), 2)
            build.assert_not_called()

    def test_hardlinked_output(self):
        source = self.repo / "source"
        source.write_bytes(b"original")
        out = self.repo / "plan.json"
        out.hardlink_to(source)
        review_plan.write_plan(out, "new")
        self.assertEqual(source.read_bytes(), b"original")
        self.assertEqual(out.read_bytes(), b"new")
        with patch.object(review_plan.os, "replace", side_effect=OSError):
            with self.assertRaises(OSError):
                review_plan.write_plan(out, "failed")
        self.assertEqual(out.read_bytes(), b"new")
        self.assertEqual(len(list(self.repo.iterdir())), 2)


class CommandLine(unittest.TestCase):
    def run_main(self, *args):
        with redirect_stderr(io.StringIO()) as errors:
            code = review_plan.main(list(args))
        return code, errors.getvalue()

    def test_rejects_option_like_revisions(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(self.run_main("--repo", folder, "--mode", "range", "--from", "--output=x")[0], 2)
            self.assertEqual(self.run_main("--repo", folder, "--mode", "range")[0], 2)
            self.assertEqual(self.run_main("--repo", folder, "--mode", "commit")[0], 2)

    def test_refuses_to_write_inside_the_reviewed_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            code, errors = self.run_main("--repo", folder, "--mode", "tree", "--out", str(Path(folder) / "plan.json"))
            self.assertEqual(code, 2)
            self.assertIn("inside the reviewed folder", errors)
            self.assertFalse((Path(folder) / "plan.json").exists())

    def test_missing_folder(self):
        self.assertEqual(self.run_main("--repo", str(Path(tempfile.gettempdir()) / "no-such-folder-crc"))[0], 2)


if __name__ == "__main__":
    unittest.main()
