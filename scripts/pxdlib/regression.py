"""Compare two runs (baseline vs candidate): fixed, persisting, new, regressed, not re-tested.

A baseline finding that is absent from the candidate run counts as **fixed only if the candidate
run re-produced the evidence it rested on**. Otherwise it is "not re-tested". Absence of
evidence is never reported as a fix.
  - measurement evidence: the same measurement file name exists in the candidate run;
  - synthetic evidence: the candidate run has tester runs for the same task_id;
  - anything else (expert judgement, code reading): only when named in `retested_ids`.
Matching uses (task_id or where without scheme/host) + category + a shared flag, so renumbered
IDs and a different host/port still line up.
"""
import re
from pathlib import Path

from .merge import _norm


def _place(f):
    w = f.get("task_id") or f.get("where") or ""
    return _norm(re.sub(r"^[a-z]+://[^/]+", "", w.strip()))


def _sig(f):
    return (_place(f), f["category"])


def _same(a, b):
    return _sig(a) == _sig(b) and bool(set(a["flags"]) & set(b["flags"]))


def run_context(run_dir):
    """What a run re-produced: measurement file names and synthetic task ids."""
    d = Path(run_dir)
    meas = {p.name for p in (d / "measurements").glob("*")} if (d / "measurements").exists() else set()
    tasks = set()
    for p in (d / "testers").glob("*.json") if (d / "testers").exists() else []:
        tasks.add(p.name.split("-P-")[0])
    return {"measurement_files": meas, "tasks": tasks}


def _retested(f, ctx, retested_ids):
    if f["finding_id"] in retested_ids:
        return True
    if ctx is None:
        return False
    needs = []
    if f.get("measurement_refs"):
        needs.append(all(Path(r.split("#")[0]).name in ctx["measurement_files"] for r in f["measurement_refs"]))
    if "synthetic-opinion" in f.get("evidence_basis", []) or f.get("source_method") in ("blind-test", "goal-driven", "first-impression", "return-user", "stress-context"):
        if f.get("task_id"):
            needs.append(f["task_id"] in ctx["tasks"])
    other = set(f.get("evidence_basis", [])) - {"measurement", "synthetic-opinion", "observed-behaviour"}
    if other:  # expert judgement / code reading / real-user data need an explicit re-check
        needs.append(False)
    return bool(needs) and all(needs)


def diff(baseline, candidate, ctx=None, retested_ids=()):
    retested_ids = set(retested_ids)
    base = [f for f in baseline if f.get("kind", "problem") == "problem"]
    cand = [f for f in candidate if f.get("kind", "problem") == "problem"]
    fixed, persisting, not_retested, new = [], [], [], []
    matched = set()
    for b in base:
        idx = next((i for i, c in enumerate(cand) if i not in matched and _same(b, c)), None)
        if idx is not None:
            matched.add(idx)
            c = cand[idx]
            persisting.append({"baseline": b["finding_id"], "candidate": c["finding_id"], "title": c["title"],
                               "severity_change": f"{b['severity']}->{c['severity']}"})
        elif _retested(b, ctx, retested_ids):
            fixed.append(b)
        else:
            not_retested.append(b)
    for i, c in enumerate(cand):
        if i not in matched:
            new.append(c)
    regressions = [c for c in new if "FUNCTIONAL_REGRESSION" in c["flags"] or c["severity"] in ("blocker", "critical")]
    lost_positives = [p for p in baseline if p.get("kind") == "positive" and p.get("preserve")
                      and _retested(p, ctx, retested_ids)
                      and not any(q.get("kind") == "positive" and _sig(q) == _sig(p) for q in candidate)]
    if regressions or lost_positives:
        verdict = "regressed"
    elif fixed and not new and not persisting:
        verdict = "improved"
    elif fixed:
        verdict = "mixed"
    else:
        verdict = "no-change"
    return {
        "fixed": [{"finding_id": f["finding_id"], "title": f["title"]} for f in fixed],
        "persisting": persisting,
        "not_retested": [{"finding_id": f["finding_id"], "title": f["title"]} for f in not_retested],
        "new": [{"finding_id": f["finding_id"], "title": f["title"], "severity": f["severity"]} for f in new],
        "regressions": [{"finding_id": f["finding_id"], "title": f["title"]} for f in regressions],
        "lost_preserved_positives": [{"finding_id": p["finding_id"], "title": p["title"]} for p in lost_positives],
        "verdict": verdict,
        "coverage_note": f"{len(not_retested)} baseline finding(s) were not re-tested and are not counted as fixed",
    }


def compare_versions(base_run, cand_run, ctx=None, retested_ids=()):
    """Each run = {'manifest':..., 'findings':[...], 'score':{...}|None, 'task_stats':{...}}"""
    d = diff(base_run["findings"], cand_run["findings"], ctx, retested_ids)
    bs, cs = (base_run.get("score") or {}).get("score"), (cand_run.get("score") or {}).get("score")
    tasks = {}
    for t in set(base_run.get("task_stats", {})) | set(cand_run.get("task_stats", {})):
        b = base_run.get("task_stats", {}).get(t, {})
        c = cand_run.get("task_stats", {}).get(t, {})
        tasks[t] = {"success_rate": [b.get("success_rate"), c.get("success_rate")],
                    "median_efficiency": [b.get("median_efficiency"), c.get("median_efficiency")]}
    d.update({
        "baseline_run": base_run["manifest"]["run_id"], "candidate_run": cand_run["manifest"]["run_id"],
        "versions": [base_run["manifest"].get("service_version"), cand_run["manifest"].get("service_version")],
        "score": [bs, cs], "score_delta": round(cs - bs, 1) if bs is not None and cs is not None else None,
        "tasks": tasks,
        "comparable": base_run["manifest"].get("platform") == cand_run["manifest"].get("platform"),
    })
    return d
