"""Unit tests for PXD core (stdlib unittest). Run: python -m unittest discover -s tests -v"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from pxdlib import adapters, calibrate, flags, memory, merge, regression, score  # noqa: E402
from pxdlib.schema import load_schema, validate, validate_named  # noqa: E402

RUN = "20261125-0900-audit"


def finding(**kw):
    f = {"finding_id": "PXD-001", "run_id": RUN, "title": "Example finding", "source_agent": "synthetic-user",
         "source_method": "blind-test", "category": "UX", "flags": ["HESITATION"], "severity": "minor",
         "confidence": "medium", "evidence_status": "observed", "evidence_basis": ["observed-behaviour"],
         "status": "open"}
    f.update(kw)
    return f


def trun(run, verified, claimed=True, **kw):
    r = {"task_id": "signup", "persona_id": "P-busy", "run": run, "claimed_success": claimed,
         "verified_success": verified, "stop_reason": "done", "steps_taken": 4, "steps": []}
    r.update(kw)
    return r


class SchemaTests(unittest.TestCase):
    def test_valid_finding(self):
        self.assertEqual(validate_named(finding(), "finding"), [])

    def test_missing_and_bad_enum(self):
        f = finding(severity="huge")
        del f["confidence"]
        errs = validate_named(f, "finding")
        self.assertTrue(any("confidence" in e for e in errs))
        self.assertTrue(any("huge" in e for e in errs))

    def test_unknown_flag_rejected(self):
        self.assertTrue(validate_named(finding(flags=["MADE_UP"]), "finding"))

    def test_unexpected_property_rejected(self):
        self.assertTrue(any("unexpected" in e for e in validate_named(finding(score=99), "finding")))

    def test_pattern_and_bool_not_integer(self):
        self.assertTrue(validate_named(finding(finding_id="X-1"), "finding"))
        self.assertTrue(validate({"a": True}, {"type": "object", "properties": {"a": {"type": "integer"}}}))

    def test_persona_requires_give_up(self):
        p = {"persona_id": "P-a", "version": 1, "name": "A", "basis": "hypothesis", "goal": "g", "context": "c",
             "digital_literacy": 2, "patience": 2, "max_retries": 1, "step_budget": 10, "give_up_when": []}
        self.assertTrue(any("at least 1" in e for e in validate_named(p, "persona")))
        p["give_up_when"] = ["asked for a card before seeing value"]
        self.assertEqual(validate_named(p, "persona"), [])

    def test_all_schemas_load(self):
        for n in ["finding", "persona", "scenario", "tester-run", "evaluation", "run"]:
            self.assertIn("type", load_schema(n))


class FlagTests(unittest.TestCase):
    SC = {"signup": {"task_id": "signup", "optimal_steps": 4, "start": "/signup", "goal": "make an account", "test_type": "blind-test"}}

    def test_false_success_is_critical_once(self):
        runs = [trun(1, False, claimed=True), trun(2, True), trun(3, True)]
        found, weak, stats = flags.aggregate(runs, self.SC, RUN)
        fl = {f["flags"][0] for f in found}
        self.assertIn("FALSE_SUCCESS", fl)
        self.assertIn("TASK_FAILED", fl)
        self.assertAlmostEqual(stats["signup"]["success_rate"], 0.667, places=3)
        for f in found:
            self.assertEqual(validate_named(f, "finding"), [], f)

    def test_minor_flag_needs_two_of_three(self):
        step = {"n": 1, "action": "click", "confusion": "What is 'Workspace'?"}
        runs = [trun(1, True, steps=[step]), trun(2, True), trun(3, True)]
        found, weak, _ = flags.aggregate(runs, self.SC, RUN)
        self.assertFalse([f for f in found if "UNCLEAR_LABEL" in f["flags"]])
        self.assertTrue([w for w in weak if "UNCLEAR_LABEL" in w["flags"]])
        runs[1]["steps"] = [step]
        found, _, _ = flags.aggregate(runs, self.SC, RUN)
        self.assertEqual([f["runs_affected"] for f in found if "UNCLEAR_LABEL" in f["flags"]], ["2/3"])

    def test_inefficient_path_thresholds(self):
        self.assertIn(("INEFFICIENT_PATH", "minor"), [(f, s) for f, s, _ in flags.run_flags(trun(1, True, steps_taken=7), 4)])
        self.assertIn(("INEFFICIENT_PATH", "major"), [(f, s) for f, s, _ in flags.run_flags(trun(1, True, steps_taken=9), 4)])
        self.assertNotIn("INEFFICIENT_PATH", [f for f, _, _ in flags.run_flags(trun(1, True, steps_taken=6), 4)])

    def test_discoverability_and_unverified(self):
        r = trun(1, None, claimed=False, stop_reason="stuck", where_i_expected_it="top menu")
        names = [f for f, _, _ in flags.run_flags(r)]
        self.assertIn("UNVERIFIED", names)
        self.assertIn("DISCOVERABILITY", names)
        self.assertNotIn("TASK_FAILED", names)  # unverified is not failed

    def test_hesitation_before_wrong_turn_is_major(self):
        steps = [{"n": 1, "action": "look", "hesitation": ["Menu", "Profile"], "confidence": 2},
                 {"n": 2, "action": "click Profile", "matched_expectation": False}]
        got = [(f, s) for f, s, _ in flags.run_flags(trun(1, True, steps=steps))]
        self.assertIn(("HESITATION", "major"), got)


class MergeTests(unittest.TestCase):
    def test_merge_same_where_shared_flag(self):
        a = finding(finding_id="PXD-001", where="/signup", flags=["HESITATION"], severity="minor")
        b = finding(finding_id="PXD-002", where="/signup ", flags=["HESITATION", "UNCLEAR_LABEL"], severity="major",
                    source_agent="ui-quality-auditor", evidence_status="verified", evidence_basis=["measurement"])
        c = finding(finding_id="PXD-003", where="/home", flags=["HESITATION"])
        out = merge.merge([a, b, c])
        self.assertEqual(len(out), 2)
        m = out[0]
        self.assertEqual(m["severity"], "major")
        self.assertEqual(m["evidence_status"], "verified")
        self.assertEqual(set(m["flags"]), {"HESITATION", "UNCLEAR_LABEL"})
        self.assertEqual(sorted(m["merged_from"]), ["PXD-001", "PXD-002"])
        self.assertEqual([f["finding_id"] for f in out], ["PXD-001", "PXD-002"])
        for f in out:
            self.assertEqual(validate_named(f, "finding"), [])

    def test_cluster_beats_where_and_positive_never_merges(self):
        a = finding(finding_id="PXD-001", where="/a", root_cause_cluster="value-before-signup", flags=["ONBOARDING_FRICTION"], category="CX")
        b = finding(finding_id="PXD-002", where="/b", root_cause_cluster="value-before-signup", flags=["DELAYED_VALUE"], category="CX")
        p = finding(finding_id="PXD-003", where="/a", kind="positive", flags=["POSITIVE"], severity="polish")
        out = merge.merge([a, b, p])
        self.assertEqual(len(out), 2)
        self.assertEqual(out[-1]["kind"], "positive")


class ScoreTests(unittest.TestCase):
    def ev(self, **scores):
        return {"run_id": RUN, "areas": {k: {"score": v, "rationale": "rationale text here", "evidence_status": "observed"} for k, v in scores.items()}}

    def test_weighted_example_from_design(self):
        r = score.weighted_score(self.ev(product_value=65, ux=80, cx=55, ui=85, accessibility=90, resilience=80))
        self.assertEqual(r["score"], 74.0)
        self.assertTrue(r["complete"])

    def test_partial_score_is_marked(self):
        r = score.weighted_score(self.ev(ux=80, ui=60))
        self.assertFalse(r["complete"])
        self.assertEqual(r["score"], round((80 * 25 + 60 * 20) / 45, 1))
        self.assertIn("cx", r["missing_areas"])
        self.assertIsNone(score.weighted_score(self.ev())["score"])

    def test_gate_blocks_on_false_success_despite_high_score(self):
        r = score.weighted_score(self.ev(product_value=99, ux=99, cx=99, ui=99, accessibility=99, resilience=99))
        st, why = score.release_gate([finding(flags=["FALSE_SUCCESS"], severity="critical")], r)
        self.assertEqual(st, "blocked")
        st, _ = score.release_gate([finding(flags=["FALSE_SUCCESS"], severity="critical", status="verified-fixed")], r)
        self.assertEqual(st, "pass")

    def test_gate_conditional_and_insufficient(self):
        self.assertEqual(score.release_gate([], None)[0], "insufficient-evidence")
        self.assertEqual(score.release_gate([], score.weighted_score(self.ev(ux=90)))[0], "conditional")

    def test_priority_orders_by_severity_and_evidence(self):
        hi = finding(severity="critical", evidence_status="verified", runs_affected="3/3", effort="S")
        lo = finding(severity="minor", evidence_status="hypothesis", effort="L")
        self.assertGreater(score.priority(hi), score.priority(lo))


class RegressionTests(unittest.TestCase):
    def test_diff(self):
        base = [finding(finding_id="PXD-001", task_id="signup", flags=["TASK_FAILED"], severity="critical"),
                finding(finding_id="PXD-002", where="/home", flags=["HESITATION"]),
                finding(finding_id="PXD-003", where="/home", kind="positive", flags=["POSITIVE"], preserve=True, severity="polish")]
        cand = [finding(finding_id="PXD-001", where="/home", flags=["HESITATION"]),
                finding(finding_id="PXD-002", where="/pay", flags=["FUNCTIONAL_REGRESSION"], category="QA", severity="blocker")]
        d = regression.diff(base, cand)
        self.assertEqual([x["finding_id"] for x in d["fixed"]], ["PXD-001"])
        self.assertEqual(len(d["persisting"]), 1)
        self.assertEqual(d["regressions"][0]["finding_id"], "PXD-002")
        self.assertEqual(len(d["lost_preserved_positives"]), 1)
        self.assertEqual(d["verdict"], "regressed")

    def test_improved(self):
        d = regression.diff([finding(where="/a")], [])
        self.assertEqual(d["verdict"], "improved")


class MemoryCalibrateAdapterTests(unittest.TestCase):
    def test_memory_roundtrip_and_blind(self):
        with tempfile.TemporaryDirectory() as t:
            memory.add(t, "decision", "Move delete account to bottom", ["PXD-011"], RUN, ["settings"])
            memory.add(t, "preserve", "Keep the one-tap start button")
            self.assertEqual(len(memory.query(t)), 2)
            self.assertEqual(len(memory.query(t, kind="preserve")), 1)
            self.assertEqual(len(memory.query(t, tag="settings")), 1)
            self.assertEqual(memory.for_tester(t), [])
            with self.assertRaises(ValueError):
                memory.add(t, "answer-path", "click X then Y")

    def test_calibrate(self):
        real = [{"step": "onboarding", "users": 1000}, {"step": "activation", "users": 300}]
        syn = [{"step": "onboarding", "reached": 3, "of": 3}, {"step": "activation", "reached": 3, "of": 3}]
        out = calibrate.compare(real, syn)
        st = {s["step"]: s["status"] for s in out["steps"]}
        self.assertEqual(st["onboarding"], "not-comparable")
        self.assertEqual(st["activation"], "synthetic-too-optimistic")

    def test_uicheck_adapter(self):
        res = {"page": "demo.html", "viewports": {"360": {"overflow": {"overflow_px": 40, "viewport": 360}, "contrast": [{"text": "a"}], "targets": [{"hard": True}]},
                                                   "1280": {"overflow": {"overflow_px": 0, "viewport": 1280}, "contrast": [{"text": "a"}]}}}
        out = adapters.from_uicheck(res, RUN, "measurements/uicheck.json")
        keys = {f["title"].split("(")[-1].rstrip(")") for f in out}
        self.assertTrue(any("overflow" in f["title"].lower() for f in out))
        self.assertTrue(any(f["severity"] == "critical" and "2.5.8" in f["title"] for f in out))
        for f in out:
            self.assertEqual(validate_named(f, "finding"), [], f)
        self.assertTrue(keys)

    def test_android_adapter(self):
        res = {"screen": "Home", "screenshot": "screenshots/before/home.png",
               "checks": {"small_targets": [{"text": "x", "bounds": "[0,0][40,40]", "dp": "26x26dp"}], "unlabelled_controls": [], "offscreen_text": []}}
        out = adapters.from_android_audit(res, RUN, "measurements/android.json")
        self.assertEqual(len(out), 1)
        self.assertEqual(validate_named(out[0], "finding"), [])


class CliTests(unittest.TestCase):
    def run_cli(self, *args, cwd=None):
        return subprocess.run([sys.executable, str(ROOT / "scripts" / "pxd.py"), *args], capture_output=True, text=True, cwd=cwd)

    def test_init_validate_verify_report(self):
        with tempfile.TemporaryDirectory() as t:
            r = self.run_cli("init-run", "--mode", "audit", "--depth", "quick", "--target", "demo", "--platform", "static-html", "--root", t)
            self.assertEqual(r.returncode, 0, r.stderr)
            run_dir = Path(r.stdout.strip())
            m = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(validate_named(m, "run"), [])
            (run_dir / "screenshots/before/a.png").write_bytes(b"png")
            fs = [finding(run_id=m["run_id"], screenshot_refs=["screenshots/before/a.png"]),
                  finding(finding_id="PXD-002", run_id=m["run_id"], screenshot_refs=["screenshots/before/missing.png"])]
            fp = run_dir / "findings.json"
            fp.write_text(json.dumps(fs), encoding="utf-8")
            self.assertEqual(self.run_cli("validate", str(fp)).returncode, 0)
            r = self.run_cli("verify-evidence", str(fp), "--run-dir", str(run_dir))
            self.assertEqual(r.returncode, 1)
            self.run_cli("verify-evidence", str(fp), "--run-dir", str(run_dir), "--write")
            after = json.loads(fp.read_text(encoding="utf-8"))
            self.assertEqual([f["evidence_status"] for f in after], ["observed", "unverified"])
            r = self.run_cli("report", str(run_dir))
            self.assertEqual(r.returncode, 0, r.stderr)
            text = (run_dir / "reports/executive-summary.md").read_text(encoding="utf-8")
            self.assertIn("not scored", text)

    def test_validate_rejects_duplicates(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "f.json"
            p.write_text(json.dumps([finding(), finding()]), encoding="utf-8")
            r = self.run_cli("validate", str(p))
            self.assertEqual(r.returncode, 1)
            self.assertIn("duplicate", r.stdout)


if __name__ == "__main__":
    unittest.main()
