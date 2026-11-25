"""Turn blind synthetic-user run reports into findings.

Per-run flag rules and the per-task aggregation thresholds follow ux-stranger's
references/flag-rules.md (MIT, BigDaveP/ux-stranger). PXD keeps verified_success
separate from claimed_success: only the director/evidence analyst sets it.
"""
from collections import defaultdict
from statistics import median


def run_flags(run, optimal_steps=None):
    """Return a list of (flag, severity, detail) for one run."""
    out = []
    verified = run.get("verified_success")
    claimed = run.get("claimed_success")
    steps = run.get("steps", [])
    optimal = optimal_steps or run.get("optimal_steps")

    if verified is None:
        out.append(("UNVERIFIED", "minor", "verified_success not set; success could not be checked"))
    if verified is False:
        out.append(("TASK_FAILED", "critical", f"stop_reason={run.get('stop_reason')}"))
        if claimed:
            out.append(("FALSE_SUCCESS", "critical", "tester believed it worked; verification says it did not"))
    if verified is True and run.get("confirmation_seen") is False:
        out.append(("NO_CONFIRMATION", "major", "succeeded but saw no confirmation"))
    if run.get("stop_reason") == "broken":
        out.append(("BROKEN", "critical", "tester hit a broken state"))
    if verified is True and optimal:
        ratio = run.get("steps_taken", 0) / optimal
        if ratio > 1.5:
            out.append(("INEFFICIENT_PATH", "major" if ratio > 2.0 else "minor", f"{run.get('steps_taken')}/{optimal} steps ({ratio:.2f}x)"))
    if run.get("stop_reason") == "stuck" and run.get("where_i_expected_it"):
        out.append(("DISCOVERABILITY", "critical", f"expected it at: {run['where_i_expected_it']}"))
    if verified is True and run.get("overall_ease") is not None and run["overall_ease"] <= 2:
        out.append(("LOW_EASE", "minor", f"ease {run['overall_ease']}/5"))

    backtracks = [s for s in steps if s.get("backtrack")]
    if backtracks:
        out.append(("BACKTRACK", "major" if len(backtracks) >= 2 else "minor", f"{len(backtracks)} backtrack(s)", ))
    wrong = [s for s in steps if s.get("matched_expectation") is False]
    if wrong:
        out.append(("WRONG_TURN", "major" if len(wrong) >= 3 else "minor", f"{len(wrong)} unmet expectation(s)"))
    for i, s in enumerate(steps):
        if len(s.get("hesitation") or []) >= 2 and (s.get("confidence") or 5) <= 2:
            nxt = steps[i + 1] if i + 1 < len(steps) else {}
            sev = "major" if nxt.get("matched_expectation") is False else "minor"
            out.append(("HESITATION", sev, f"step {s.get('n')}: {', '.join(s['hesitation'])}"))
        if s.get("confusion"):
            out.append(("UNCLEAR_LABEL", "minor", f"step {s.get('n')}: {s['confusion']}"))
        if s.get("error_seen") and s.get("knew_how_to_fix") is False:
            out.append(("UNHELPFUL_ERROR", "major", f"step {s.get('n')}: {s['error_seen']}"))
    return out


def aggregate(runs, scenarios, run_id, start_id=1):
    """Group runs per task, apply the >=2-of-3 / >=40% / critical-once rule, return (findings, weak_signals, stats)."""
    by_task = defaultdict(list)
    for r in runs:
        by_task[r["task_id"]].append(r)
    findings, weak, stats = [], [], {}
    next_id = start_id
    for task_id, task_runs in sorted(by_task.items()):
        sc = scenarios.get(task_id, {})
        n = len(task_runs)
        verified = [r for r in task_runs if r.get("verified_success") is True]
        ratios = [r["steps_taken"] / sc["optimal_steps"] for r in verified if sc.get("optimal_steps")]
        stats[task_id] = {
            "runs": n,
            "verified_successes": len(verified),
            "unverified_runs": sum(1 for r in task_runs if r.get("verified_success") is None),
            "success_rate": round(len(verified) / n, 3) if n else None,
            "median_efficiency": round(median(ratios), 2) if ratios else None,
        }
        flag_runs = defaultdict(list)  # flag -> [(run, severity, detail)]
        for r in task_runs:
            for flag, sev, detail in run_flags(r, sc.get("optimal_steps")):
                if flag == "UNVERIFIED":
                    continue
                flag_runs[flag].append((r, sev, detail))
        for flag, hits in sorted(flag_runs.items()):
            # a run is identified by persona + run number (every persona's first run is run 1)
            k = len({(h[0].get("persona_id"), h[0]["run"]) for h in hits})
            severities = [h[1] for h in hits]
            sev = "critical" if "critical" in severities else ("major" if "major" in severities else "minor")
            threshold = 2 if n == 3 else max(1, -(-int(n * 4) // 10))  # ceil(0.4 n)
            is_finding = k >= threshold or sev == "critical"
            entry = {
                "finding_id": f"PXD-{next_id:03d}",
                "run_id": run_id,
                "title": f"{flag.replace('_', ' ').title()} on task '{task_id}'",
                "kind": "problem",
                "source_agent": "synthetic-user",
                "source_method": _method(sc.get("test_type")),
                "category": "UX",
                "flags": [flag],
                "severity": sev,
                "confidence": "high" if k >= max(2, threshold) else "medium",
                "evidence_status": "observed",
                "evidence_basis": ["observed-behaviour", "synthetic-opinion"],
                "affected_personas": sorted({h[0]["persona_id"] for h in hits}),
                "runs_affected": f"{k}/{n}",
                "task_id": task_id,
                "where": sc.get("start", ""),
                "expected_outcome": sc.get("goal", ""),
                "actual_outcome": "; ".join(sorted({h[2] for h in hits}))[:600],
                "screenshot_refs": sorted({s.get("screenshot") for h in hits for s in h[0].get("steps", []) if s.get("screenshot")}),
                "persona_quotes": [s["think_aloud"] for h in hits for s in h[0].get("steps", []) if s.get("think_aloud")][:3],
                "status": "open",
            }
            if is_finding:
                findings.append(entry)
                next_id += 1
            else:
                entry["finding_id"] = f"WEAK-{len(weak) + 1:03d}"
                weak.append(entry)
    return findings, weak, stats


def _method(test_type):
    mapping = {"onboarding-hva": "goal-driven", "regression": "regression", None: "blind-test"}
    return mapping.get(test_type, test_type or "blind-test")
