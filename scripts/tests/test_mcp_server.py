"""MCP 2026-07-28 conformance of the stdio server, with synthetic inputs only."""
import json
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import mcp_server as server

META = {"io.modelcontextprotocol/protocolVersion": "2026-07-28", "io.modelcontextprotocol/clientCapabilities": {}}


def call(method, params=None, ident=1, meta=True):
    params = dict(params or {})
    if meta:
        params["_meta"] = META
    return server.respond({"jsonrpc": "2.0", "id": ident, "method": method, "params": params})


class Protocol(unittest.TestCase):
    def test_discover(self):
        result = call("server/discover")["result"]
        self.assertEqual(result["resultType"], "complete")
        self.assertEqual(result["supportedVersions"], ["2026-07-28"])
        self.assertEqual(result["capabilities"], {"tools": {}})
        self.assertEqual(result["_meta"]["io.modelcontextprotocol/serverInfo"]["name"], "code-review-cauldron")
        self.assertGreaterEqual(result["ttlMs"], 0)
        self.assertIn(result["cacheScope"], ("public", "private"))

    def test_meta_and_versions(self):
        self.assertEqual(call("server/discover", meta=False)["error"]["code"], -32602)
        bad = server.respond({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {"_meta": dict(
            META, **{"io.modelcontextprotocol/protocolVersion": "1900-01-01"})}})
        self.assertEqual(bad["error"]["code"], -32022)
        self.assertEqual(bad["error"]["data"], {"supported": ["2026-07-28"], "requested": "1900-01-01"})
        no_caps = {"io.modelcontextprotocol/protocolVersion": "2026-07-28"}
        self.assertEqual(server.respond({"jsonrpc": "2.0", "id": 3, "method": "tools/list",
                                         "params": {"_meta": no_caps}})["error"]["code"], -32602)
        legacy = server.respond({"jsonrpc": "2.0", "id": 4, "method": "initialize",
                                 "params": {"protocolVersion": "2025-11-25"}})
        self.assertEqual(legacy["error"]["code"], -32022)
        self.assertIn("2026-07-28", legacy["error"]["message"])

    def test_messages(self):
        self.assertIsNone(server.respond({"jsonrpc": "2.0", "method": "notifications/cancelled",
                                          "params": {"requestId": 1}}))
        self.assertEqual(call("resources/list")["error"]["code"], -32601)
        self.assertEqual(server.respond({"jsonrpc": "2.0", "id": None, "method": "tools/list"})["error"]["code"], -32600)
        self.assertEqual(server.respond([1])["error"]["code"], -32600)
        self.assertEqual(call("tools/list", {"cursor": "x"})["error"]["code"], -32602)

    def test_tools_list(self):
        first, second = call("tools/list")["result"], call("tools/list")["result"]
        self.assertEqual(first, second)
        self.assertEqual(first["resultType"], "complete")
        names = [tool["name"] for tool in first["tools"]]
        self.assertEqual(names, ["plan_review", "scan_protocols", "resolve_apis", "fetch_docs", "read_sections",
                                 "prior_findings", "analysis_chain",
                                 "check_coverage"])
        for tool in first["tools"]:
            self.assertRegex(tool["name"], r"^[A-Za-z0-9_.-]{1,128}$")
            self.assertEqual(tool["inputSchema"]["type"], "object")
            self.assertIn("annotations", tool)
        self.assertIn("ttlMs", first)

    def test_tool_errors(self):
        self.assertEqual(call("tools/call", {"name": "nope"})["error"]["code"], -32602)
        for bad in (["read_sections"], {"x": 1}, None):
            self.assertEqual(call("tools/call", {"name": bad})["error"]["code"], -32602)
        self.assertEqual(call("tools/list")["result"]["resultType"], "complete")
        result = call("tools/call", {"name": "read_sections", "arguments": {"bogus": 1}})["result"]
        self.assertTrue(result["isError"])
        self.assertEqual(result["resultType"], "complete")
        result = call("tools/call", {"name": "plan_review", "arguments": {"repo": "x", "out": "y", "group_size": 0}})
        self.assertIn("at least 1", result["result"]["content"][0]["text"])

    def test_read_sections(self):
        with tempfile.TemporaryDirectory() as temp:
            (Path(temp) / "a.md").write_text("# Rules\nCall Open first.\n# Errors\nnone\n", encoding="utf-8")
            listed = call("tools/call", {"name": "read_sections", "arguments": {"source": "a.md", "research": temp}})
            result = listed["result"]
            self.assertFalse(result["isError"])
            self.assertEqual([s["id"] for s in result["structuredContent"]["sections"]], ["rules", "errors"])
            self.assertEqual(json.loads(result["content"][0]["text"]), result["structuredContent"])
            found = call("tools/call", {"name": "read_sections",
                                        "arguments": {"source": "a.md", "research": temp, "contains": "Open"}})
            self.assertEqual(found["result"]["structuredContent"]["sections"][0]["text"], "Call Open first.")
            escape = call("tools/call", {"name": "read_sections", "arguments": {"source": "../x.md", "research": temp}})
            self.assertTrue(escape["result"]["isError"])


    def test_call_log_and_analysis_chain(self):
        with tempfile.TemporaryDirectory() as temp:
            (Path(temp) / "a.md").write_text("# Rules\nCall Open first.\n", encoding="utf-8")
            log = str(Path(temp) / "calls.jsonl")
            call("tools/call", {"name": "read_sections", "arguments": {"source": "a.md", "research": temp, "log": log}})
            call("tools/call", {"name": "read_sections", "arguments": {"source": "zz.md", "research": temp, "log": log}})
            lines = [json.loads(x) for x in Path(log).read_text(encoding="utf-8").splitlines()]
            self.assertEqual([(x["tool"], x["isError"]) for x in lines], [("read_sections", False), ("read_sections", True)])
            self.assertNotIn("log", lines[0]["arguments"])
            chain = call("tools/call", {"name": "analysis_chain", "arguments": {"log": log}})["result"]
            self.assertEqual(chain["structuredContent"]["calls"], 2)
            markdown = chain["structuredContent"]["markdown"]
            self.assertTrue(markdown.startswith("<details>") and markdown.endswith("</details>"))
            self.assertIn("1. `read_sections` (ok", markdown)
            self.assertIn("2. `read_sections` (failed", markdown)

    def test_log_inside_the_reviewed_folder_is_refused(self):
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp) / "repo"
            repo.mkdir()
            kept = repo / "keep.txt"
            kept.write_text("same", encoding="utf-8")
            result = call("tools/call", {"name": "plan_review", "arguments": {
                "repo": str(repo), "out": str(kept), "log": str(kept)}})["result"]
            self.assertTrue(result["isError"])
            self.assertIn("inside the reviewed folder", result["content"][0]["text"])
            self.assertEqual(kept.read_text(encoding="utf-8"), "same")
            plan = Path(temp) / "plan.json"
            plan.write_text(json.dumps({"repo": str(repo)}), encoding="utf-8")
            result = call("tools/call", {"name": "resolve_apis", "arguments": {
                "plan": str(plan), "log": str(repo / "new.jsonl")}})["result"]
            self.assertTrue(result["isError"])
            self.assertFalse((repo / "new.jsonl").exists())

    def test_a_bad_repo_path_is_refused_without_ending_the_server(self):
        with tempfile.TemporaryDirectory() as temp:
            log = str(Path(temp) / "calls.jsonl")
            result = call("tools/call", {"name": "plan_review", "arguments": {
                "repo": "D:/x\0y", "out": str(Path(temp) / "plan.json"), "log": log}})["result"]
            self.assertTrue(result["isError"])
            self.assertEqual(call("tools/list")["result"]["resultType"], "complete")

    def test_coverage_answer_shows_in_the_chain(self):
        with tempfile.TemporaryDirectory() as temp:
            log = Path(temp) / "calls.jsonl"
            entry = {"time": "t", "tool": "check_coverage", "arguments": {}, "isError": False, "summary": "{}"}
            log.write_text(json.dumps(dict(entry, ok=False)) + "\n" + json.dumps(dict(entry, ok=True)) + "\n",
                           encoding="utf-8")
            markdown = call("tools/call", {"name": "analysis_chain", "arguments": {"log": str(log)}})[
                "result"]["structuredContent"]["markdown"]
            self.assertIn("1. `check_coverage` (ran, not ok", markdown)
            self.assertIn("2. `check_coverage` (ok", markdown)
            result = {"isError": False, "structuredContent": {"ok": False}, "content": [{"text": "{}"}]}
            server.record_call("check_coverage", {"log": str(log)}, result)
            self.assertFalse(json.loads(log.read_text(encoding="utf-8").splitlines()[-1])["ok"])

    def test_fetch_docs_returns_only_its_own_page_and_adds_signals(self):
        with tempfile.TemporaryDirectory() as temp:
            store, skills = Path(temp) / "store", Path(temp) / "skills"
            script = skills / server.STUDY_FETCH
            script.parent.mkdir(parents=True)
            store.mkdir()
            script.write_text("", encoding="utf-8")
            folder = store / "documentation" / "software" / "python-builtins"
            other = store / "documentation" / "os" / "deletefilew"

            def fake_run(command, **kwargs):
                # The page this call saves, and a page another run saves into the store at the same time.
                for where, ident in ((folder, "py-1"), (other, "ms-2")):
                    where.mkdir(parents=True, exist_ok=True)
                    (where / f"{ident}.page.html").write_text("<title>x</title>", encoding="utf-8")
                    summary = where / f"SUMMARY_{ident}.md"
                    if not summary.exists():  # the study script keeps a summary's body
                        summary.write_text("---\nid: x\n---\n", encoding="utf-8")
                text = (f"Saved py-1 (documentation, computer_science/software) in:\n  {folder}\n"
                        "  - py-1.page.html\n  the study itself: py-1.page.html\n")
                return subprocess.CompletedProcess(command, 0, "", text)

            arguments = {"url": "https://docs.python.org/3/library/functions.html", "field": "software",
                         "research": str(store), "signals": ["any", "len"]}
            with unittest.mock.patch.object(server.subprocess, "run", fake_run), \
                    unittest.mock.patch.dict(server.os.environ, {"DEVSKILLS": str(skills)}):
                result = call("tools/call", {"name": "fetch_docs", "arguments": arguments})["result"]
                again = call("tools/call", {"name": "fetch_docs", "arguments": dict(arguments, signals=["len", "iter"])})
                bad = call("tools/call", {"name": "fetch_docs", "arguments": dict(arguments, signals=["a, b"])})
            self.assertFalse(result["isError"], result)
            self.assertEqual(result["structuredContent"]["sources"],
                             ["documentation/software/python-builtins/py-1.page.html"])
            summary = (folder / "SUMMARY_py-1.md").read_text(encoding="utf-8")
            self.assertEqual([line for line in summary.splitlines() if line.startswith("Signals:")],
                             ["Signals: any, len, iter"])
            self.assertFalse(again["result"]["isError"])
            self.assertTrue(bad["result"]["isError"])

    def test_fetch_docs_gives_a_name_only_when_the_title_has_none(self):
        with tempfile.TemporaryDirectory() as temp:
            store, skills = Path(temp) / "store", Path(temp) / "skills"
            store.mkdir()
            script = skills / server.STUDY_FETCH
            script.parent.mkdir(parents=True)
            script.write_text("", encoding="utf-8")
            folder = store / "documentation" / "software" / "kept"
            commands = []

            def fake_run(command, **kwargs):
                commands.append(command)
                if "--name" not in command and kwargs.get("timeout") and len(commands) == 1 and refuse[0]:
                    return subprocess.CompletedProcess(command, 1, "", "error: The title '' gives no folder name; "
                                                       "give --name with at most 5 words")
                folder.mkdir(parents=True, exist_ok=True)
                (folder / "p.page.html").write_text("<title>x</title>", encoding="utf-8")
                return subprocess.CompletedProcess(command, 0, "", f"Updated p (documentation, x) in:\n  {folder}\n"
                                                   "  the study itself: p.page.html\n")

            arguments = {"url": "https://example.org/a", "field": "software", "name": "new-name", "research": str(store)}
            with unittest.mock.patch.object(server.subprocess, "run", fake_run), \
                    unittest.mock.patch.dict(server.os.environ, {"DEVSKILLS": str(skills)}):
                refuse = [False]
                stored = call("tools/call", {"name": "fetch_docs", "arguments": arguments})["result"]
                self.assertFalse(stored["isError"], stored)
                self.assertEqual([("--name" in c) for c in commands], [False])
                commands.clear()
                refuse = [True]
                fresh = call("tools/call", {"name": "fetch_docs", "arguments": arguments})["result"]
                self.assertFalse(fresh["isError"], fresh)
                self.assertEqual([("--name" in c) for c in commands], [False, True])

    def test_fetch_docs_reads_the_file_name_before_a_check_note(self):
        with tempfile.TemporaryDirectory() as temp:
            store, skills = Path(temp) / "store", Path(temp) / "skills"
            store.mkdir()
            script = skills / server.STUDY_FETCH
            script.parent.mkdir(parents=True)
            script.write_text("", encoding="utf-8")
            folder = store / "documentation" / "software" / "checked"

            def fake_run(command, **kwargs):
                folder.mkdir(parents=True, exist_ok=True)
                (folder / "p (1).page.html").write_text("<title>x</title>", encoding="utf-8")
                return subprocess.CompletedProcess(
                    command, 0, "", f"Updated p (documentation, x) in:\n  {folder}\n  the study itself: p (1).page.html "
                    "(published, checked against the record, and confirmed: the owner (2016))\n")

            arguments = {"url": "https://example.org/a", "field": "software", "research": str(store)}
            with unittest.mock.patch.object(server.subprocess, "run", fake_run), \
                    unittest.mock.patch.dict(server.os.environ, {"DEVSKILLS": str(skills)}):
                result = call("tools/call", {"name": "fetch_docs", "arguments": arguments})["result"]
            self.assertFalse(result["isError"], result)
            self.assertEqual(result["structuredContent"]["sources"], ["documentation/software/checked/p (1).page.html"])

    def test_prior_findings_needs_a_fixed_head(self):
        with tempfile.TemporaryDirectory() as temp:
            plan = Path(temp) / "plan.json"
            plan.write_text(json.dumps({"plan_id": "p", "repo": temp, "files": []}), encoding="utf-8")
            result = call("tools/call", {"name": "prior_findings", "arguments": {
                "plan": str(plan), "repository": "o/r", "pull_request": 1, "out": str(Path(temp) / "p.json")}})
            self.assertTrue(result["result"]["isError"])
            self.assertIn("range or commit mode", result["result"]["content"][0]["text"])


class Stdio(unittest.TestCase):
    def test_one_message_per_line_and_exit_on_close(self):
        lines = [json.dumps({"jsonrpc": "2.0", "id": "d", "method": "server/discover", "params": {"_meta": META}}),
                 "", "{not json", json.dumps({"jsonrpc": "2.0", "method": "notifications/cancelled",
                                              "params": {"requestId": "d"}}),
                 json.dumps({"jsonrpc": "2.0", "id": 7, "method": "tools/list", "params": {"_meta": META}})]
        done = subprocess.run([sys.executable, "-X", "utf8", "-I", "-B", str(Path(server.__file__))],
                              input="\n".join(lines) + "\n", capture_output=True, text=True, encoding="utf-8",
                              timeout=60, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), check=False)
        self.assertEqual(done.returncode, 0)
        replies = [json.loads(line) for line in done.stdout.splitlines()]
        self.assertEqual([r["id"] for r in replies], ["d", None, 7])
        self.assertEqual(replies[1]["error"]["code"], -32700)

    def test_a_fault_outside_a_tool_answers_and_the_next_request_runs(self):
        import io
        lines = [json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {"_meta": META}}),
                 json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {"_meta": META}})]
        out = io.StringIO()
        real, calls = server.respond, []

        def flaky(message):
            calls.append(message["id"])
            if message["id"] == 1:
                raise RuntimeError("boom")
            return real(message)

        with unittest.mock.patch.object(server, "respond", flaky):
            server.serve(io.StringIO("\n".join(lines) + "\n"), out)
        replies = [json.loads(line) for line in out.getvalue().splitlines()]
        self.assertEqual(replies[0], {"jsonrpc": "2.0", "id": 1,
                                      "error": {"code": -32603, "message": "Internal error: RuntimeError"}})
        self.assertEqual(replies[1]["result"]["resultType"], "complete")


if __name__ == "__main__":
    unittest.main()
