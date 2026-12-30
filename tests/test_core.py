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

    def test_runs_counted_per_persona(self):
        # regression: three personas each on their run 1 must count as 3 runs, not 1
        runs = [dict(trun(1, False, claimed=False), persona_id=p) for p in ("P-a", "P-b", "P-c")]
        found, _, stats = flags.aggregate(runs, self.SC, RUN)
        tf = [f for f in found if "TASK_FAILED" in f["flags"]][0]
        self.assertEqual(tf["runs_affected"], "3/3")
        self.assertEqual(tf["affected_personas"], ["P-a", "P-b", "P-c"])
        self.assertEqual(stats["signup"]["success_rate"], 0.0)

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
        self.assertEqual(sorted(m["merged_from"]), ["synthetic-user:PXD-001", "ui-quality-auditor:PXD-002"])
        self.assertEqual([f["finding_id"] for f in out], ["PXD-001", "PXD-002"])
        for f in out:
            self.assertEqual(validate_named(f, "finding"), [])

    def test_human_title_wins_and_origins_dedupe(self):
        auto = finding(finding_id="PXD-001", title="Hesitation on task 'add'", root_cause_cluster="c1", severity="minor")
        auto2 = finding(finding_id="PXD-001", title="Wrong Turn on task 'add'", root_cause_cluster="c1", flags=["WRONG_TURN"])
        human = finding(finding_id="PXD-105", title="Add action hidden behind an unlabelled icon", root_cause_cluster="c1",
                        source_agent="ui-quality-auditor", severity="critical", proposed_after="Visible + Add button")
        out = merge.merge([auto, auto2, human])
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["title"], "Add action hidden behind an unlabelled icon")
        self.assertEqual(out[0]["proposed_after"], "Visible + Add button")
        self.assertEqual(out[0]["merged_from"], ["synthetic-user:PXD-001", "ui-quality-auditor:PXD-105"])

    def test_korean_where_is_compared_not_erased(self):
        # The old ASCII-only normaliser turned every Korean `where` into "" (never equal).
        a = finding(finding_id="PXD-001", where="설정 화면", flags=["HESITATION"])
        b = finding(finding_id="PXD-002", where="설정 화면", flags=["HESITATION"], source_agent="product-designer")
        c = finding(finding_id="PXD-003", where="홈 화면", flags=["HESITATION"])
        self.assertEqual(len(merge.merge([a, b, c])), 2)

    def test_agents_disagreeing_on_category_merge_on_same_evidence(self):
        # Korean example pair: the same unlabelled switches, QA from evidence-qa, UI from the designer.
        qa = finding(finding_id="PXD-105", category="QA", flags=["ACCESSIBILITY_FAILURE"], severity="critical",
                     title="알림 스위치 5개에 이름이 없고, 글자를 눌러도 켜지지 않음", where="알림 설정: 주간 요약 받기 외 4개",
                     root_cause_cluster="settings-switch-semantics", measurement_refs=["measurements/android-settings.json"],
                     screenshot_refs=["screenshots/before/settings.png"], source_agent="evidence-qa-analyst")
        ui = finding(finding_id="PXD-419", category="UI", flags=["ACCESSIBILITY_FAILURE"], severity="major",
                     title="알림 스위치 5개가 라벨과 묶이지 않아 화면 낭독기에서 이름 없이 읽히고 라벨 탭이 안 됨",
                     where="Settings / 모든 Switch 행", measurement_refs=["measurements/android-settings.json#unlabelled_controls"],
                     screenshot_refs=["screenshots/before/settings.png"], source_agent="product-designer")
        edge_a = finding(finding_id="PXD-108", category="UI", flags=["VISUAL_CLUTTER"], title="목록 아래쪽 모서리에 정체 모를 작은 그림자가 계속 보임",
                         screenshot_refs=["screenshots/before/home.png", "screenshots/before/list.png", "screenshots/before/settings.png"])
        edge_b = finding(finding_id="PXD-410", category="UI", flags=["VISUAL_CLUTTER"], source_agent="product-designer",
                         title="목록 아래쪽 모서리의 회색 반투명 가로 줄(의도한 요소인지 확인 필요)",
                         screenshot_refs=["screenshots/before/home.png", "screenshots/before/list.png", "screenshots/before/detail.png", "screenshots/before/settings.png"])
        out = merge.merge([qa, ui, edge_a, edge_b])
        self.assertEqual(len(out), 2)
        self.assertEqual(out[0]["severity"], "critical")
        self.assertEqual(sorted(out[0]["merged_from"]), ["evidence-qa-analyst:PXD-105", "product-designer:PXD-419"])

    def test_different_problems_on_the_same_screenshot_stay_apart(self):
        # Same split-view screenshot and flag, different problems (selection vs zoom level).
        a = finding(finding_id="PXD-414", flags=["MENTAL_MODEL_MISMATCH"], where="Compare / 오른쪽 사진 초록 밑줄",
                    title="비교 화면에서 선택(편집 대상) 사진 의미가 얇은 초록 밑줄로만 표시됨", screenshot_refs=["screenshots/before/compare.png"])
        b = finding(finding_id="PXD-417", flags=["MENTAL_MODEL_MISMATCH"], where="Compare / 하단 확대 비율",
                    title="비교 화면 하단 확대 비율이 어느 사진의 비율인지 알 수 없음", screenshot_refs=["screenshots/before/compare.png"])
        self.assertEqual(len(merge.merge([a, b])), 2)

    def test_explicit_different_clusters_never_merge(self):
        a = finding(finding_id="PXD-001", title="같은 제목", root_cause_cluster="c1", measurement_refs=["m.json"])
        b = finding(finding_id="PXD-002", title="같은 제목", root_cause_cluster="c2", measurement_refs=["m.json"])
        self.assertEqual(len(merge.merge([a, b])), 2)

    def test_tester_step_without_screenshot_is_valid(self):
        run = {"task_id": "t1", "persona_id": "P-a", "run": 1, "claimed_success": False, "stop_reason": "stuck", "steps_taken": 1,
               "steps": [{"n": 1, "screen": "home", "action": "tap", "screenshot": None}]}
        self.assertEqual(validate_named(run, "tester-run"), [])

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

    def test_unverified_blocker_does_not_block(self):
        r = score.weighted_score(self.ev(product_value=80, ux=80, cx=80, ui=80, accessibility=80, resilience=80))
        cand = finding(flags=["ACCESSIBILITY_FAILURE"], category="QA", severity="critical", evidence_status="unverified", status="unverified")
        st, why = score.release_gate([cand], r)
        self.assertEqual(st, "conditional")
        self.assertIn("unverified potential blocker", why[0])
        st, why = score.release_gate([cand, finding(finding_id="PXD-002", flags=["FALSE_SUCCESS"], severity="critical")], r)
        self.assertEqual(st, "blocked")
        self.assertTrue(any(w.startswith("to verify") for w in why))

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
        ctx = {"measurement_files": set(), "tasks": {"signup"}}
        d = regression.diff(base, cand, ctx, retested_ids=["PXD-003"])
        self.assertEqual([x["finding_id"] for x in d["fixed"]], ["PXD-001"])
        self.assertEqual(len(d["persisting"]), 1)
        self.assertEqual(d["regressions"][0]["finding_id"], "PXD-002")
        self.assertEqual(len(d["lost_preserved_positives"]), 1)
        self.assertEqual(d["verdict"], "regressed")

    def test_absent_but_not_retested_is_not_fixed(self):
        # regression for the dogfood bug: findings missing from a narrower re-test were called "fixed"
        meas = finding(finding_id="PXD-001", where="http://127.0.0.1:8765/a", category="QA", flags=["RESPONSIVE_BREAK"],
                       evidence_basis=["measurement"], measurement_refs=["measurements/render-states.jsonl#overflow"])
        synth = finding(finding_id="PXD-002", task_id="add", evidence_basis=["observed-behaviour", "synthetic-opinion"])
        expert = finding(finding_id="PXD-003", where="/hero", category="Product", flags=["VALUE_UNCLEAR"], evidence_basis=["expert-judgement"])
        ctx = {"measurement_files": {"uicheck-a.json"}, "tasks": set()}
        d = regression.diff([meas, synth, expert], [], ctx)
        self.assertEqual(d["fixed"], [])
        self.assertEqual(len(d["not_retested"]), 3)
        self.assertEqual(d["verdict"], "no-change")
        ctx["measurement_files"].add("render-states.jsonl")
        ctx["tasks"].add("add")
        d = regression.diff([meas, synth, expert], [], ctx, retested_ids=["PXD-003"])
        self.assertEqual(len(d["fixed"]), 3)
        self.assertEqual(d["verdict"], "improved")

    def test_host_port_does_not_break_matching(self):
        a = finding(where="http://127.0.0.1:8765/signup.html", category="QA", flags=["ACCESSIBILITY_FAILURE"])
        b = finding(where="http://127.0.0.1:8766/signup.html", category="QA", flags=["ACCESSIBILITY_FAILURE"])
        d = regression.diff([a], [b], {"measurement_files": set(), "tasks": set()})
        self.assertEqual(len(d["persisting"]), 1)
        self.assertEqual(d["new"], [])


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

    def test_uicheck_same_item_across_widths_counts_once(self):
        item = {"sel": "a.muted", "ratio": 1.9}
        res = {"page": "p", "viewports": {w: {"overflow": {"overflow_px": 0, "viewport": int(w)}, "contrast": [item]} for w in ("360", "768", "1280")}}
        out = adapters.from_uicheck(res, RUN, "m.json")
        self.assertIn("1 candidate(s)", out[0]["title"])
        self.assertIn("360,768,1280", out[0]["actual_outcome"])

    def test_android_adapter(self):
        res = {"screen": "Home", "screenshot": "screenshots/before/home.png",
               "checks": {"small_targets": [{"text": "x", "bounds": "[0,0][40,40]", "dp": "26x26dp"}], "unlabelled_controls": [], "offscreen_text": []}}
        out = adapters.from_android_audit(res, RUN, "measurements/android.json")
        self.assertEqual(len(out), 1)
        self.assertEqual(validate_named(out[0], "finding"), [])


class CliTests(unittest.TestCase):
    def run_cli(self, *args, cwd=None):
        return subprocess.run([sys.executable, str(ROOT / "scripts" / "pxd.py"), *args], capture_output=True, text=True, cwd=cwd)

    def test_init_run_with_several_modes(self):
        with tempfile.TemporaryDirectory() as t:
            base = ["--depth", "quick", "--target", "demo", "--platform", "web", "--root", t]
            r = self.run_cli("init-run", "--mode", "audit, cx,audit", *base)
            self.assertEqual(r.returncode, 0, r.stderr)
            m = json.loads((Path(r.stdout.strip()) / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual((m["mode"], m["modes"]), ("audit", ["audit", "cx"]))
            self.assertTrue(m["run_id"].endswith("-audit"))
            self.assertEqual(validate_named(m, "run"), [])
            for bad in ("audit,nope", ","):
                self.assertNotEqual(self.run_cli("init-run", "--mode", bad, *base).returncode, 0, bad)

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
