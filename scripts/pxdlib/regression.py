"""Compare two runs (baseline vs candidate): which findings were fixed, persist, are new, regressed.

Matching uses (task_id or where) + category + any shared flag, so renumbered IDs still line up.
Version comparison = the same diff plus score and task-success deltas.
"""
from .merge import _norm


def _sig(f):
    return (_norm(f.get("task_id") or f.get("where")), f["category"])


def _same(a, b):
    return _sig(a) == _sig(b) and bool(set(a["flags"]) & set(b["flags"]))


def diff(baseline, candidate):
    base = [f for f in baseline if f.get("kind", "problem") == "problem"]
    cand = [f for f in candidate if f.get("kind", "problem") == "problem"]
    fixed, persisting, new = [], [], []
    matched = set()
    for b in base:
        hit = next((c for i, c in enumerate(cand) if i not in matched and _same(b, c)), None)
        if hit is None:
            fixed.append(b)
        else:
            matched.add(cand.index(hit))
            persisting.append({"baseline": b["finding_id"], "candidate": hit["finding_id"], "title": hit["title"],
                               "severity_change": f"{b['severity']}->{hit['severity']}"})
    for i, c in enumerate(cand):
        if i not in matched:
            new.append(c)
    regressions = [c for c in new if "FUNCTIONAL_REGRESSION" in c["flags"] or c["severity"] in ("blocker", "critical")]
    # positives that disappeared = possible regression of a preserved element
    lost_positives = [p for p in baseline if p.get("kind") == "positive" and p.get("preserve")
                      and not any(q.get("kind") == "positive" and _sig(q) == _sig(p) for q in candidate)]
    return {
        "fixed": [{"finding_id": f["finding_id"], "title": f["title"]} for f in fixed],
        "persisting": persisting,
        "new": [{"finding_id": f["finding_id"], "title": f["title"], "severity": f["severity"]} for f in new],
        "regressions": [{"finding_id": f["finding_id"], "title": f["title"]} for f in regressions],
        "lost_preserved_positives": [{"finding_id": p["finding_id"], "title": p["title"]} for p in lost_positives],
        "verdict": "regressed" if regressions or lost_positives else ("improved" if fixed and not new else ("mixed" if fixed else "no-change")),
    }


def compare_versions(base_run, cand_run):
    """Each run = {'manifest':..., 'findings':[...], 'score':{...}|None, 'task_stats':{...}}"""
    d = diff(base_run["findings"], cand_run["findings"])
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
