"""Synthetic fixtures for the external-call inventory, section splitting and cited verdicts."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import api_contracts as contracts

PAGE = """<html><head><title>x</title><script>MoveFileExW()</script></head><body>
<nav><a>MoveFileExW nav</a></nav>
<main><h1 id="syntax">MoveFileExW function</h1><pre>BOOL MoveFileExW(LPCWSTR a, LPCWSTR b, DWORD f);</pre>
<h2 id="remarks">Remarks</h2><p>If MOVEFILE_REPLACE_EXISTING is set, an existing file is replaced.</p>
<h2>Return value</h2><p>Nonzero on success.</p><h2>Return value</h2><p>again</p></main></body></html>"""


class Inventory(unittest.TestCase):
    def test_calls_on_changed_lines_only(self):
        lines = ['if (MoveFileExW(a, b, MOVEFILE_REPLACE_EXISTING)) {', '  log("Fake(x)"); // Hidden(y)',
                 '  while (x) { obj.append(1); ptr->Close(); }', 'untouched(1);']
        found = contracts.calls("a.c", lines, [[1, 3]])
        self.assertEqual(set(found), {"MoveFileExW", "log", "append", "Close"})
        self.assertEqual(found["MoveFileExW"], [1])

    def test_block_comments_and_docstrings_span_lines(self):
        lines = ["/* opens here", "   the boot (folder) path", "   ends */ Real(1); /* again", "x */ Two(2);"]
        self.assertEqual(contracts.calls("a.h", lines, None), {"Real": [3], "Two": [4]})
        lines = ['"""Doc', "mentions fake(x)", '"""', "real(1)", "y = '''a''' + bb(2)"]
        self.assertEqual(contracts.calls("a.py", lines, None), {"real": [4], "bb": [5]})

    def test_imports_hash_comments_and_cmdlets(self):
        self.assertEqual(contracts.calls("a.py", ["import os  # x(", "x = os.path.join(a)  # skip(b)"], None),
                         {"join": [2]})
        found = contracts.calls("a.ps1", ["Get-Item -Path $p | Remove-Item  # Set-Item"], None)
        self.assertEqual(set(found), {"Get-Item", "Remove-Item"})

    def test_python_keywords_are_not_calls_but_c_raise_is(self):
        lines = ["try:", "    x = fetch(1)", "except (OSError, ValueError):", "    raise KeyError(x)",
                 "assert (x)", "del (y)"]
        self.assertEqual(contracts.calls("a.py", lines, None), {"fetch": [2], "KeyError": [4]})
        self.assertEqual(contracts.calls("a.c", ["raise(SIGINT);"], None), {"raise": [1]})

    def test_rust_keywords_are_not_calls(self):
        lines = ["let (earlier, documents) = (scanned.get(), output.documents.len());",
                 "match (read_first, after) {", "let mut x = ref_count(1);"]
        self.assertEqual(contracts.calls("client.rs", lines, None),
                         {"get": [1], "len": [1], "ref_count": [3]})
        self.assertIn("let", contracts.calls("a.js", ["let (a) = f;"], None))

    def test_definitions(self):
        yes = [("static int helper(int a)", "helper"), ("def helper(x):", "helper"), ("#define FOO(x) x", "FOO"),
               ("function Get-Thing {", "Get-Thing"), ("func (r *T) Serve(w io.Writer) {", "Serve"),
               ("    public async Task Run(int a)", "Run"), ("const go = (a) => a", "go"),
               ("int Widget::paint(Canvas c)", "paint"), ("typedef int (*cb)(void);", "cb")]
        for line, name in yes:
            self.assertTrue(contracts.defines(line, name), line)
        for line, name in [("    helper(1);", "helper"), ("x = helper(1)", "helper"), ("print(helper)", "print"),
                           ("return helper(a);", "helper")]:
            self.assertFalse(contracts.defines(line, name), line)

    def test_calls_in_statements_are_not_definitions(self):
        for line in ("return open(path)", "if helper(x) {", "    yield fetch(url)", "else run(task)",
                     "raise Error(text)", "print(value)"):
            name = line.split("(")[0].split()[-1]
            self.assertFalse(contracts.defines(line, name), line)
        items = [{"path": "a.py", "status": "modified", "changed": [[2, 2]]}]
        contracts.inventory(items, {"a.py": ["def load(path):", "    return open(path)"]}, False, Path("."), None,
                            None, False)
        self.assertEqual(items[0]["apis"], [{"symbol": "open", "lines": [2]}])

    def test_parameters_and_local_imports_are_definitions(self):
        yes = [("def run(callback):", "callback"), ("function go(a, cb) {", "cb"), ("const f = (cb) => cb()", "cb"),
               ("fn apply(f: F, x: u8) -> u8 {", "f"), ("from .helpers import execute as run_task", "run_task"),
               ("from ..pkg.util import (load, save)", "save"), ("import { start as boot } from './boot.js'", "boot"),
               ("const { parse } = require('../lib/parse')", "parse"), ("handler = lambda event: event", "event"),
               ("def read(path, opener=open):", "opener"), ("def read(path: Path):", "path"),
               ("def f(*args, **kwargs):", "kwargs"), ("func serve(h Handler) {", "h")]
        for line, name in yes:
            self.assertTrue(contracts.defines(line, name), line)
        for line, name in [("def read(path, opener=open):", "open"), ("def read(path: Path):", "Path"),
                           ("def read(path: Path = Path(cwd)):", "cwd"), ("(cb = fallback) => cb()", "fallback"),
                           ("handler = lambda event=default: event", "default"),
                           ("from os import path", "path"), ("import { readFile } from 'node:fs'", "readFile"),
                           ("const { join } = require('path')", "join"), ("run(callback)", "callback")]:
            self.assertFalse(contracts.defines(line, name), line)

    def test_workspace_search_reads_committed_blobs(self):
        calls = []

        def git(repo, *args):
            calls.append(args)
            return b"f" * 40 + b"\n" if args[0] == "rev-parse" else b""
        contracts.defined(Path("."), None, ["Thing"], {}, git, True)
        self.assertEqual(calls[0][:3], ("rev-parse", "--verify", "--quiet"))
        self.assertEqual(calls[1][-2:], ("f" * 40, "--"))

        def no_commits(repo, *args):
            raise RuntimeError("no HEAD")
        self.assertEqual(contracts.defined(Path("."), None, ["Thing"], {}, no_commits, True), set())

    def test_inventory_drops_names_the_repository_defines(self):
        items = [{"path": "a.c", "status": "modified", "changed": [[2, 2]]}]
        texts = {"a.c": ["static int helper(int a)", "helper(MoveFileExW(x));"]}
        grep = []

        def git(repo, *args):
            grep.append(args)
            return b"HEAD:b.c\x003\x00int CreateThing(void)\nHEAD:b.c\x009\x00  MoveFileExW(a);\n"
        contracts.inventory(items, texts, False, Path("."), "HEAD", git, True)
        self.assertEqual(items[0]["apis"], [{"symbol": "MoveFileExW", "lines": [2]}])
        self.assertEqual(grep[0][:8], ("grep", "-z", "-n", "-I", "-w", "-F", "--no-color", "--no-column"))
        self.assertEqual(grep[0][-2:], ("HEAD", "--"))
        contracts.inventory(items, {"a.c": ["CreateThing();"]}, True, Path("."), "HEAD", git, True,
                            ["**/.env"], lambda p: p == "b.c")
        self.assertEqual(grep[-1][-2:], ("--", ":(exclude,glob,icase)**/.env"))
        self.assertEqual(items[0]["apis"], [{"symbol": "CreateThing", "lines": [1]}])
        contracts.inventory(items, {"a.c": ["CreateThing();", "x"]}, True, Path("."), "HEAD", git, True)
        self.assertEqual(items[0]["apis"], [])


class Sections(unittest.TestCase):
    def test_html_inside_main_without_chrome(self):
        sections = contracts.sections_from_text(PAGE, ".html")
        self.assertEqual([s["id"] for s in sections], ["syntax", "remarks", "return-value", "return-value-2"])
        self.assertIn("BOOL MoveFileExW", sections[0]["text"])
        self.assertNotIn("nav", " ".join(s["text"] for s in sections))

    def test_definition_terms_with_ids_are_sections(self):
        page = ('<main><h2 id="built-in-functions">Built-in functions</h2><p>Always available.</p>'
                '<dl class="py function"><dt class="sig" id="any">any(iterable, /)<a class="headerlink">¶</a></dt>'
                '<dd><p>Return True if any element is true.</p></dd></dl>'
                '<dl><dt id="len">len(s)</dt><dd><p>Return the length.</p></dd></dl>'
                '<dl><dt>term</dt><dd>A glossary entry without an id.</dd></dl></main>')
        sections = {s["id"]: s for s in contracts.sections_from_text(page, ".html")}
        self.assertEqual(list(sections), ["built-in-functions", "any", "len"])
        self.assertEqual(sections["any"]["title"], "any(iterable, /)¶")
        self.assertIn("any element is true", sections["any"]["text"])
        self.assertNotIn("length", sections["any"]["text"])
        self.assertIn("glossary entry", sections["len"]["text"])

    def test_markdown_headings_skip_fences(self):
        text = "intro\n# Rules\nbody\n```\n# not a heading\n```\n## More\nend\n"
        self.assertEqual([s["id"] for s in contracts.sections_from_text(text, ".md")], ["intro", "rules", "more"])
        self.assertEqual([s["id"] for s in contracts.sections_from_text("a\n# b\n", ".ts")], ["all"])


class Cited(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.store = Path(temp.name) / "store"
        page = self.store / "documentation" / "os" / "movefileexw"
        page.mkdir(parents=True)
        (page / "p.page.html").write_text(PAGE, encoding="utf-8")
        (page / "SUMMARY_p.md").write_text("Signals: MoveFileExW\n", encoding="utf-8")
        (Path(temp.name) / "outside.md").write_text("# a\nMoveFileExW\n", encoding="utf-8")
        self.plan = {"files": [{"path": "a.c", "status": "modified",
                                "apis": [{"symbol": "MoveFileExW", "lines": [4]}]}]}

    def problems(self, verdict, store="set", lines=None):
        report = {"files": [{"path": "a.c", "status": "M", "state": "reviewed", "apis": verdict}]}
        found = []
        contracts.check(self.plan, report, self.store if store == "set" else store,
                        lambda path, n: (lines or {}).get((path, n)), lambda code, detail: found.append(code))
        return found

    def test_verdicts(self):
        cite = {"verdict": "conforms", "source": "documentation/os/movefileexw/p.page.html", "section": "syntax",
                "note": "replaces the target as the page says"}
        self.assertEqual(self.problems({"MoveFileExW": cite}), [])
        self.assertEqual(self.problems({}), ["unchecked_api"])
        self.assertEqual(self.problems({"MoveFileExW": dict(cite, note=" ")}), ["unchecked_api"])
        self.assertEqual(self.problems({"MoveFileExW": dict(cite, section="nope")}), ["bad_api_source"])
        self.assertEqual(self.problems({"MoveFileExW": dict(cite, section="return-value")}), ["api_not_in_section"])
        self.assertEqual(self.problems({"MoveFileExW": dict(cite, source="../outside.md")}), ["bad_api_source"])
        self.assertEqual(self.problems({"MoveFileExW": dict(cite, verdict="assumed")}), ["bad_api_verdict"])
        self.assertEqual(self.problems({"MoveFileExW": cite}, store=None), ["no_research_store"])

    def test_cited_page_must_document_the_name(self):
        opinion = self.store / "opinions" / "blog"
        opinion.mkdir(parents=True)
        (opinion / "b.md").write_text("# Thoughts\nMoveFileExW is fine\n", encoding="utf-8")
        other = self.store / "documentation" / "os" / "other"
        other.mkdir(parents=True)
        (other / "o.md").write_text("# CopyFile\nSee also MoveFileExW.\n", encoding="utf-8")
        titled = self.store / "documentation" / "os" / "titled"
        titled.mkdir(parents=True)
        (titled / "t.md").write_text("# MoveFileExW function\nReplaces files.\n", encoding="utf-8")
        cite = {"verdict": "conforms", "section": "thoughts", "note": "n", "source": "opinions/blog/b.md"}
        self.assertEqual(self.problems({"MoveFileExW": cite}), ["source_not_about_api"])
        cite.update(source="documentation/os/other/o.md", section="copyfile")
        self.assertEqual(self.problems({"MoveFileExW": cite}), ["source_not_about_api"])
        cite.update(source="documentation/os/titled/t.md", section="movefileexw-function")
        self.assertEqual(self.problems({"MoveFileExW": cite}), [])
        resolved = contracts.resolve(["MoveFileExW"], self.store)["resolved"]["MoveFileExW"]
        self.assertEqual(sorted({r["source"] for r in resolved}),
                         ["documentation/os/movefileexw/p.page.html", "documentation/os/titled/t.md"])

    def test_a_plain_word_in_a_title_is_not_documentation(self):
        wsl = self.store / "documentation" / "software" / "wsl"
        wsl.mkdir(parents=True)
        (wsl / "w.md").write_text("# Import any Linux distribution to use with WSL\nUse any tar file.\n",
                                  encoding="utf-8")
        source = "documentation/software/wsl/w.md"
        self.assertFalse(contracts.about(self.store, source, "any"))
        self.assertEqual(contracts.resolve(["any"], self.store)["unresolved"], ["any"])
        self.plan["files"][0]["apis"] = [{"symbol": "any", "lines": [4]}]
        cite = {"verdict": "conforms", "source": source, "section": "import-any-linux-distribution-to-use-with-wsl",
                "note": "n"}
        self.assertEqual(self.problems({"any": cite}), ["source_not_about_api"])
        (wsl / "SUMMARY_w.md").write_text("Signals: any\n", encoding="utf-8")
        self.assertTrue(contracts.about(self.store, source, "any"))
        for title, name in (("any(iterable)", "any"), ("dict.get", "get"), ("std::move", "move"),
                            ("CreateFileW function", "CreateFileW"), ("strcpy_s, wcscpy_s", "wcscpy_s")):
            self.assertTrue(contracts.titles_code(title, name), title)
        for title, name in (("How to get started", "get"), ("Path handling", "Path"), ("anything", "any")):
            self.assertFalse(contracts.titles_code(title, name), title)

    def test_internal_needs_a_defining_line(self):
        verdict = {"MoveFileExW": {"verdict": "internal", "defined_at": "lib/w.c:7", "note": "local wrapper"}}
        self.assertEqual(self.problems(verdict, lines={("lib/w.c", 7): "BOOL MoveFileExW(int a)"}), [])
        self.assertEqual(self.problems(verdict, lines={("lib/w.c", 7): "  MoveFileExW(a);"}), ["bad_api_definition"])

    def test_skipped_files_and_plans_without_calls(self):
        report = {"files": [{"path": "a.c", "status": "M", "state": "skipped", "reason": "x"}]}
        found = []
        contracts.check(self.plan, report, None, lambda *a: None, lambda *a: found.append(a))
        contracts.check({"files": [{"path": "a.c", "status": "modified"}]}, {"files": []}, None,
                        lambda *a: None, lambda *a: found.append(a))
        self.assertEqual(found, [])

    def test_resolve(self):
        result = contracts.resolve(["MoveFileExW", "HcsGrantVmAccess"], self.store)
        self.assertEqual(result["unresolved"], ["HcsGrantVmAccess"])
        self.assertEqual(result["resolved"]["MoveFileExW"][0],
                         {"source": "documentation/os/movefileexw/p.page.html", "section": "syntax",
                          "title": "MoveFileExW function"})


if __name__ == "__main__":
    unittest.main()
