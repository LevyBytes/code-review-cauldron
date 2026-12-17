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
                         ("review", ["references/application-languages/go.md"]))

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
        self.assertEqual(self.verdict("src/main.rs")[1], ["references/systems-languages/rust.md"])
        self.assertEqual(self.verdict("Gemfile")[1], ["references/application-languages/ruby.md"])
        self.assertEqual(self.verdict(".github/workflows/ci.yml")[1], ["references/infrastructure-and-ci/github-workflows.md"])
        self.assertEqual(self.verdict("config/app.yml")[1], ["references/data-and-schemas/yaml.md"])
        self.assertEqual(self.verdict("web/package.json")[1], ["references/build-manifests/package-json.md"])
        self.assertEqual(self.verdict("po/messages.pot")[1], ["references/localization/pot.md"])
        self.assertEqual(self.verdict("src/util.h")[1], ["references/general-checks.md"])
        self.assertEqual(len(self.verdict("ios/View.swift")[1]), 2)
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
                     "open-code-review-rule-layers", "pr-agent-guidance", "pr-agent-tools"}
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
        self.assertEqual(records[3]["path"], "src/c.rs")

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
