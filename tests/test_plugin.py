"""Structural tests for the plugin package: manifests, agents, Blind Context Isolation, workflows."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODES = ["discover", "persona", "simulate", "benchmark", "ux", "cx", "ui", "plan", "design", "compare", "audit", "improve", "regression", "full"]
AGENTS = ["product-strategist", "ux-planner", "persona-researcher", "synthetic-user", "cx-growth-analyst",
          "design-strategist", "product-designer", "ui-quality-auditor", "evidence-qa-analyst", "implementation-agent"]


def frontmatter(path):
    text = path.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    assert m, f"{path} has no frontmatter"
    out = {}
    for line in m.group(1).splitlines():
        k, _, v = line.partition(":")
        out[k.strip()] = v.strip()
    return out, text[m.end():]


class ManifestTests(unittest.TestCase):
    def test_plugin_and_marketplace(self):
        plugin = json.loads((ROOT / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
        market = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))
        self.assertRegex(plugin["name"], r"^[a-z0-9-]+$")
        self.assertEqual(market["plugins"][0]["name"], plugin["name"])
        self.assertEqual(market["plugins"][0]["source"], "./")
        self.assertIn("name", market["owner"])
        self.assertEqual(sorted(p.name for p in (ROOT / ".claude-plugin").iterdir()), ["icon.png", "marketplace.json", "plugin.json"])

    def test_mcp_servers(self):
        mcp = json.loads((ROOT / ".mcp.json").read_text(encoding="utf-8"))["mcpServers"]
        self.assertEqual(set(mcp), {"browser", "android"})
        self.assertIn("${CLAUDE_PLUGIN_ROOT}/runners/android/adb_mcp.js", mcp["android"]["args"])
        self.assertTrue(any(re.match(r"@playwright/mcp@\d", a) for a in mcp["browser"]["args"]), "pin the Playwright MCP version")


class AgentTests(unittest.TestCase):
    def test_all_agents_present_with_frontmatter(self):
        for a in AGENTS:
            fm, body = frontmatter(ROOT / "agents" / f"{a}.md")
            self.assertEqual(fm["name"], a)
            self.assertTrue(fm.get("description"))
            self.assertTrue(fm.get("tools"), f"{a} must declare tools explicitly")
            self.assertNotIn("hooks", fm)          # ignored for plugin agents
            self.assertNotIn("mcpServers", fm)
            self.assertNotIn("permissionMode", fm)
            self.assertGreater(len(body), 400)

    def test_blind_context_isolation(self):
        fm, _ = frontmatter(ROOT / "agents" / "synthetic-user.md")
        tools = [t.strip() for t in fm["tools"].split(",")]
        for t in tools:
            self.assertTrue(t.startswith(("mcp__plugin_pxd_browser__", "mcp__plugin_pxd_android__")), t)
        forbidden = {"Read", "Grep", "Glob", "Bash", "Write", "Edit", "WebFetch", "WebSearch", "Agent", "NotebookEdit"}
        self.assertFalse(forbidden & set(tools))
        for t in ["browser_evaluate", "browser_run_code_unsafe", "browser_console_messages", "browser_network_requests", "browser_file_upload"]:
            self.assertNotIn(f"mcp__plugin_pxd_browser__{t}", tools)

    def test_only_implementer_edits_source(self):
        for a in AGENTS:
            fm, _ = frontmatter(ROOT / "agents" / f"{a}.md")
            tools = {t.strip() for t in fm["tools"].split(",")}
            if "Edit" in tools:
                self.assertIn(a, {"implementation-agent", "product-designer"}, a)


class SkillTests(unittest.TestCase):
    def test_skill_frontmatter_and_modes(self):
        fm, body = frontmatter(ROOT / "skills/pxd/SKILL.md")
        self.assertEqual(fm["name"], "pxd")
        self.assertIn("$ARGUMENTS", body)
        for m in MODES:
            self.assertIn(f"`{m}`", body, m)
            self.assertTrue((ROOT / "skills/pxd/workflows" / f"{m}.md").exists(), m)

    def test_mode_picker_offers_every_mode_once(self):
        text = (ROOT / "skills/pxd/templates/mode-picker.md").read_text(encoding="utf-8")
        groups, current = [], None
        for line in text.splitlines():
            m = re.match(r"^\| (\*\*\d\..*?\*\* \((.+?)\))? ?\| `([a-z]+)` \| (.+) \|$", line)
            if not m:
                continue
            if m.group(1):
                current = []
                groups.append(current)
                self.assertLessEqual(len(m.group(2)), 12, "AskUserQuestion header limit")
            current.append(m.group(3))
        self.assertLessEqual(len(groups), 4)            # AskUserQuestion: at most 4 questions ...
        for g in groups:
            self.assertTrue(2 <= len(g) <= 4, g)        # ... with 2-4 options each
        self.assertEqual(sorted(sum(groups, [])), sorted(MODES))
        self.assertIn("multiSelect: true", text)
        body = (ROOT / "skills/pxd/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("templates/mode-picker.md", body)
        self.assertNotIn("default `audit`", body)

    def test_versions_match(self):
        v = json.loads((ROOT / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))["version"]
        market = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))
        self.assertEqual(market["plugins"][0]["version"], v)
        self.assertIn(f"version: '{v}'", (ROOT / "runners/android/adb_mcp.js").read_text(encoding="utf-8"))

    def test_referenced_files_exist(self):
        texts = [p.read_text(encoding="utf-8") for p in list((ROOT / "skills").rglob("*.md")) + list((ROOT / "agents").glob("*.md"))]
        refs = set()
        for t in texts:
            refs |= set(re.findall(r"(?:templates|frameworks|workflows)/[a-z0-9-]+\.md", t))
            refs |= set(re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/([A-Za-z0-9_./-]+\.(?:py|js))", t))
        self.assertTrue(refs)
        for r in refs:
            cand = [ROOT / r, ROOT / "skills/pxd" / r]
            self.assertTrue(any(c.exists() for c in cand), f"missing referenced file: {r}")

    def test_agents_referenced_by_skill_exist(self):
        body = (ROOT / "skills/pxd/SKILL.md").read_text(encoding="utf-8")
        for a in AGENTS:
            self.assertIn(a, body)


class DogfoodRunTests(unittest.TestCase):
    def test_committed_dogfood_run_is_valid(self):
        import sys
        sys.path.insert(0, str(ROOT / "scripts"))
        from pxdlib.schema import validate_named
        rd = ROOT / "examples/dogfood-run/20261125-0921-audit"
        self.assertEqual(validate_named(json.loads((rd / "manifest.json").read_text(encoding="utf-8")), "run"), [])
        self.assertEqual(validate_named(json.loads((rd / "evaluation.json").read_text(encoding="utf-8")), "evaluation"), [])
        for f in json.loads((rd / "findings.json").read_text(encoding="utf-8")):
            self.assertEqual(validate_named(f, "finding"), [], f["finding_id"])
            for ref in f.get("screenshot_refs", []) + [r.split("#")[0] for r in f.get("measurement_refs", [])]:
                self.assertTrue((rd / ref).exists(), ref)
        for p in (rd / "testers").glob("*.json"):
            self.assertEqual(validate_named(json.loads(p.read_text(encoding="utf-8")), "tester-run"), [], p.name)


class LicenseTests(unittest.TestCase):
    def test_mit_licenses_and_lock(self):
        lock = json.loads((ROOT / "upstream-lock.json").read_text(encoding="utf-8"))["upstreams"]
        self.assertEqual(len(lock), 7)
        for name, u in lock.items():
            self.assertRegex(u["commit"], r"^[0-9a-f]{40}$")
            if u["license"] == "MIT":
                self.assertTrue((ROOT / "licenses" / f"{name}.LICENSE").exists(), name)
        self.assertFalse(lock["autonboard"]["copied_files"])
        self.assertFalse((ROOT / "licenses" / "autonboard.LICENSE").exists())


if __name__ == "__main__":
    unittest.main()
