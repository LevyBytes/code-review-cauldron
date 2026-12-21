import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SKILL / "scripts"))
import protocol_scan  # noqa: E402

PROTOCOLS = [{"name": "TWAIN", "aliases": ["TWAIN DSM"], "sub_topic": "hardware",
              "signals": [r"\bDSM_Entry\b"], "sources": ["https://www.twain.org/specification/"]}]


class Scan(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.store = self.root / "research"
        self.store.mkdir()

    def tearDown(self):
        self.temp.cleanup()

    def plan(self, text, changed, mode="workspace", sha=None):
        data = text.encode("utf-8")
        (self.repo / "scan.rs").write_bytes(data)
        return {"repo": str(self.repo), "mode": mode, "plan_id": "p1",
                "files": [{"path": "scan.rs", "status": "modified", "changed": changed,
                           "sha256": sha or hashlib.sha256(data).hexdigest()}]}

    def test_signal_near_change_proposes_sources(self):
        lines = ["fn a() {}"] * 30 + ["let r = DSM_Entry(x);"] + ["fn b() {}"] * 30
        result = protocol_scan.scan(self.plan("\n".join(lines), [[25, 25]]), PROTOCOLS, self.store, 10)
        self.assertEqual(result["protocols"][0]["matches"],
                         [{"path": "scan.rs", "side": "new", "line": 31, "signal": "DSM_Entry"}])
        self.assertEqual(result["protocols"][0]["fetch"][0]["url"], "https://www.twain.org/specification/")
        self.assertEqual(result["protocols"][0]["fetch"][0]["field"], "computer_science/hardware")

    def test_signal_far_from_change_is_ignored(self):
        lines = ["let r = DSM_Entry(x);"] + ["fn b() {}"] * 60
        result = protocol_scan.scan(self.plan("\n".join(lines), [[50, 50]]), PROTOCOLS, self.store, 10)
        self.assertEqual(result["protocols"], [])

    def test_tree_mode_reads_whole_file(self):
        lines = ["let r = DSM_Entry(x);"] + ["fn b() {}"] * 60
        result = protocol_scan.scan(self.plan("\n".join(lines), [], mode="tree"), PROTOCOLS, self.store, 0)
        self.assertEqual(len(result["protocols"]), 1)

    def test_changed_bytes_are_not_read(self):
        result = protocol_scan.scan(self.plan("DSM_Entry", [[1, 1]], sha="0" * 64), PROTOCOLS, self.store, 5)
        self.assertEqual(result["protocols"], [])
        self.assertEqual(result["unread"][0]["reason"], "bytes differ from the plan")

    def test_stored_source_is_not_proposed_and_summary_adds_signals(self):
        folder = self.store / "documentation" / "computer_science" / "hardware" / "twain-specification"
        folder.mkdir(parents=True)
        (folder / "SUMMARY_twain.md").write_text(
            "---\ntitle: TWAIN Specification\n---\nSource: https://www.twain.org/specification/\n"
            "Signals: MSG_XFERREADY, TW_PENDINGXFERS\n", encoding="utf-8")
        result = protocol_scan.scan(self.plan("if msg == MSG_XFERREADY {", [[1, 1]]), PROTOCOLS, self.store, 0)
        found = result["protocols"][0]
        self.assertEqual(found["matches"][0]["signal"], "MSG_XFERREADY")
        self.assertEqual(found["fetch"], [])
        self.assertEqual(len(found["summaries"]), 1)

    def test_revision_plan_reads_the_snapshot_blob(self):
        from unittest import mock
        blob = b"let r = DSM_Entry(x);"
        plan = self.plan("disk copy differs", [[1, 1]], sha=hashlib.sha256(blob).hexdigest())
        plan["snapshot"] = "a" * 40
        with mock.patch.object(protocol_scan.evidence, "read", return_value=blob) as read:
            result = protocol_scan.scan(plan, PROTOCOLS, self.store, 0)
        self.assertEqual(read.call_args.args[1:3], ("a" * 40, "scan.rs"))
        self.assertEqual(result["protocols"][0]["matches"][0]["signal"], "DSM_Entry")

    def test_deletion_only_edit_is_scanned_on_the_old_side(self):
        from unittest import mock
        old = "\n".join(["fn a() {}"] * 10 + ["retry_cleanup();", "let r = DSM_Entry(x);"]).encode("utf-8")
        plan = self.plan("\n".join(["fn a() {}"] * 10 + ["let r = DSM_Entry(x);"]), [])
        plan["files"][0].update(removed=[[11, 11]], base_sha256=hashlib.sha256(old).hexdigest())
        plan["base"] = "b" * 40
        real = protocol_scan.evidence.read

        def read(repo, ref, path, git, protected):
            return old if ref == "b" * 40 else real(repo, ref, path, git, protected)
        with mock.patch.object(protocol_scan.evidence, "read", side_effect=read):
            result = protocol_scan.scan(plan, PROTOCOLS, self.store, 2)
        self.assertEqual(result["protocols"][0]["matches"][0]["side"], "old")
        self.assertEqual(result["protocols"][0]["matches"][0]["line"], 12)

    def test_https_address_does_not_make_a_summary_about_http(self):
        http = [{"name": "HTTP", "aliases": [], "sub_topic": "networks", "signals": [r"\bRetry-After\b"],
                 "sources": ["https://www.rfc-editor.org/rfc/rfc9110"]}]
        folder = self.store / "documentation" / "computer_science" / "hardware" / "twain"
        folder.mkdir(parents=True)
        (folder / "SUMMARY_twain.md").write_text("Source: https://www.twain.org/\nSignals: DSM_Entry\n", encoding="utf-8")
        result = protocol_scan.scan(self.plan("let r = DSM_Entry(x);", [[1, 1]]), http, self.store, 0)
        self.assertEqual(result["protocols"], [])

    def test_unreadable_summary_exits_with_status_2(self):
        from unittest import mock
        plan = self.root / "plan.json"
        plan.write_text(json.dumps(self.plan("x", [[1, 1]])), encoding="utf-8")
        with mock.patch.object(protocol_scan, "store_summaries", side_effect=PermissionError("denied")):
            code = protocol_scan.main(["--plan", str(plan), "--research", str(self.store)])
        self.assertEqual(code, 2)

    def test_path_outside_the_repository_is_not_read(self):
        (self.root / "secret.txt").write_text("DSM_Entry", encoding="utf-8")
        plan = {"repo": str(self.repo), "mode": "tree", "files": [{"path": "../secret.txt", "status": "modified"}]}
        result = protocol_scan.scan(plan, PROTOCOLS, self.store, 0)
        self.assertEqual(result["protocols"], [])
        self.assertIn("unreadable", result["unread"][0]["reason"])

    def test_main_rejects_missing_store(self):
        plan = self.root / "plan.json"
        plan.write_text(json.dumps(self.plan("x", [[1, 1]])), encoding="utf-8")
        code = protocol_scan.main(["--plan", str(plan), "--research", str(self.root / "missing")])
        self.assertEqual(code, 2)

    def test_bundled_signal_list_compiles(self):
        import re
        data = json.loads((SKILL / "assets" / "protocol-signals.json").read_text(encoding="utf-8"))
        for protocol in data["protocols"]:
            self.assertTrue(protocol["sources"], protocol["name"])
            for signal in protocol["signals"]:
                re.compile(signal)


if __name__ == "__main__":
    unittest.main()
