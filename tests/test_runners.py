"""Runner tests that need no device: offline Android audit and the adb MCP protocol surface."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "runners" / "android"))
import android_audit  # noqa: E402


class AndroidAuditTests(unittest.TestCase):
    def setUp(self):
        self.res = android_audit.audit((ROOT / "tests/fixtures/android-ui.xml").read_text(encoding="utf-8"), 2.625, 1080, 2400)

    def test_small_unlabelled_close_button(self):
        c = self.res["checks"]
        ids = [x["id"] for x in c["small_targets"]]
        self.assertIn("close", ids)            # 60px / 2.625 = 23dp -> hard
        self.assertNotIn("chev", ids)          # covered by its 76dp clickable parent row
        self.assertNotIn("start", ids)
        self.assertTrue(next(x for x in c["small_targets"] if x["id"] == "close")["hard"])
        self.assertIn("close", [x["id"] for x in c["unlabelled_controls"]])
        self.assertNotIn("row", [x["id"] for x in c["unlabelled_controls"]])  # child text labels it

    def test_offscreen_text(self):
        self.assertEqual(len(self.res["checks"]["offscreen_text"]), 1)

    def test_cli_offline(self):
        with tempfile.TemporaryDirectory() as t:
            out = Path(t) / "a.json"
            r = subprocess.run([sys.executable, str(ROOT / "runners/android/android_audit.py"), "--xml", str(ROOT / "tests/fixtures/android-ui.xml"),
                                "--density", "2.625", "--out", str(out), "--screen", "Fixture"], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(json.loads(out.read_text(encoding="utf-8"))["screen"], "Fixture")


class AndroidCaptureTests(unittest.TestCase):
    PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 16

    def test_multi_display_warning_is_stripped(self):
        noisy = b"[Warning] Multiple displays were found, but no display id was specified!\n" + self.PNG
        self.assertEqual(android_audit.clean_png(noisy), self.PNG)
        self.assertEqual(android_audit.clean_png(self.PNG), self.PNG)

    def test_no_png_is_an_error_not_a_broken_file(self):
        with self.assertRaises(RuntimeError):
            android_audit.clean_png(b"error: device offline")

    def test_dump_failure_is_detected(self):
        self.assertTrue(android_audit.dump_succeeded("UI hierchary dumped to: /sdcard/pxd-audit.xml"))
        self.assertFalse(android_audit.dump_succeeded("ERROR: could not get idle state."))
        self.assertFalse(android_audit.dump_succeeded(""))

    def test_mcp_server_has_the_same_guards(self):
        js = (
            "const m=require(process.argv[1]);"
            "const png=Buffer.from([0x89,0x50,0x4e,0x47,0x0d,0x0a,0x1a,0x0a,1,2]);"
            "const noisy=Buffer.concat([Buffer.from('[Warning] Multiple displays\\n'),png]);"
            "console.log(JSON.stringify({clean:m.cleanPng(noisy).equals(png),"
            "ok:m.dumpSucceeded('UI hierchary dumped to: /sdcard/x.xml'),idle:m.dumpSucceeded('ERROR: could not get idle state.')}));"
        )
        r = subprocess.run(["node", "-e", js, str(ROOT / "runners/android/adb_mcp.js")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout), {"clean": True, "ok": True, "idle": False})


class AdbMcpProtocolTests(unittest.TestCase):
    def test_tool_surface_is_screen_only(self):
        msgs = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}},
                {"jsonrpc": "2.0", "method": "notifications/initialized"},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}]
        r = subprocess.run(["node", str(ROOT / "runners/android/adb_mcp.js")], input="\n".join(json.dumps(m) for m in msgs) + "\n",
                           capture_output=True, text=True, timeout=30)
        lines = [json.loads(l) for l in r.stdout.splitlines() if l.strip()]
        self.assertEqual(lines[0]["result"]["serverInfo"]["name"], "pxd-android")
        names = {t["name"] for t in lines[1]["result"]["tools"]}
        self.assertEqual(names, {"devices", "launch", "screenshot", "screen_text", "tap", "tap_text", "long_press", "swipe", "type_text", "press", "wait"})
        # nothing that reads files, runs shell commands or shows logs
        self.assertFalse(names & {"shell", "logcat", "read_file", "pull", "exec"})


if __name__ == "__main__":
    unittest.main()
