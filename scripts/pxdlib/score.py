"""PXD Product Experience Score and release gate.

Weights: Product Value 20, UX 25, CX 20, UI 20, Accessibility 10, Resilience 5.
Areas scored null (not evaluated) are excluded and the remaining weights renormalised;
the result then says which areas were missing, so a partial score is never presented as complete.
Upstream native scores (ui-ux-audit /100, design-review /4) are reported beside, never averaged in.
"""
from .taxonomy import RELEASE_BLOCKING_FLAGS

WEIGHTS = {"product_value": 20, "ux": 25, "cx": 20, "ui": 20, "accessibility": 10, "resilience": 5}


def weighted_score(evaluation):
    areas = evaluation.get("areas", {})
    used, missing, total_w, total = {}, [], 0, 0.0
    for area, w in WEIGHTS.items():
        a = areas.get(area)
        if not a or a.get("score") is None:
            missing.append(area)
            continue
        used[area] = a["score"]
        total_w += w
        total += a["score"] * w
    if total_w == 0:
        return {"score": None, "complete": False, "missing_areas": missing, "used": used}
    return {"score": round(total / total_w, 1), "complete": not missing, "missing_areas": missing,
            "coverage_weight": total_w, "used": used}


def release_gate(findings, score_result=None):
    """Return (status, reasons). status in {'blocked', 'conditional', 'pass', 'insufficient-evidence'}."""
    reasons, to_verify = [], []
    open_ = [f for f in findings if f.get("kind", "problem") == "problem" and f.get("status") not in ("verified-fixed", "wont-fix")]
    for f in open_:
        hard = set(f["flags"]) & RELEASE_BLOCKING_FLAGS
        blocking = f["severity"] == "blocker" or hard or ("ACCESSIBILITY_FAILURE" in f["flags"] and f["severity"] == "critical")
        if not blocking:
            continue
        label = f"{f['finding_id']} {f['title']} ({', '.join(sorted(hard)) or f['severity']})"
        # only evidence-backed problems block; unchecked candidates must be verified first
        (reasons if f["evidence_status"] in ("verified", "observed") else to_verify).append(label)
    if reasons:
        return "blocked", reasons + [f"to verify: {x}" for x in to_verify]
    if to_verify:
        return "conditional", [f"unverified potential blocker: {x}" for x in to_verify]
    if score_result is None or score_result.get("score") is None:
        return "insufficient-evidence", ["no area was scored"]
    if not score_result["complete"]:
        return "conditional", [f"areas not evaluated: {', '.join(score_result['missing_areas'])}"]
    if any(f["severity"] == "critical" for f in open_):
        return "conditional", ["open critical findings remain"]
    return "pass", []


def priority(f):
    """Higher = do first. Severity x reach x evidence / effort (documented in frameworks/scoring.md)."""
    sev = {"blocker": 5, "critical": 4, "major": 3, "minor": 2, "polish": 1}[f["severity"]]
    ev = {"verified": 1.0, "observed": 0.8, "hypothesis": 0.5, "unverified": 0.3}[f["evidence_status"]]
    reach = 1.0
    ra = f.get("runs_affected")
    if ra:
        k, n = (int(x) for x in ra.split("/"))
        reach = 0.5 + (k / n if n else 0)
    core = 1.3 if f.get("journey_stage") in ("onboarding", "activation") else 1.0
    effort = {"S": 1, "M": 2, "L": 3, "XL": 5}.get(f.get("effort", "M"), 2)
    return round(sev * ev * reach * core / effort ** 0.5, 3)
