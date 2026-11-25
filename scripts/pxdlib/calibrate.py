"""Real-user calibration interface (V3).

PXD does not call analytics APIs itself. The user exports funnel data from GA4, PostHog or
Microsoft Clarity into the neutral CSV/JSON shape below (see docs/analytics-calibration.md),
and this module compares it with synthetic funnel results. Output is a calibration note,
never a replacement of real numbers by synthetic ones.

Neutral funnel format (JSON list):
  [{"step": "onboarding", "users": 1000}, {"step": "activation", "users": 420}, ...]
Synthetic funnel: from task_stats / HVA analysis: [{"step": "onboarding", "reached": 3, "of": 3}, ...]
"""
import csv
import json
from pathlib import Path

SOURCES = {"ga4", "posthog", "clarity", "generic"}


def load_real(path):
    p = Path(path)
    if p.suffix == ".csv":
        with p.open(encoding="utf-8-sig") as fh:
            rows = list(csv.DictReader(fh))
        return [{"step": r["step"], "users": int(float(r["users"]))} for r in rows]
    return json.loads(p.read_text(encoding="utf-8"))


def step_rates(real):
    out, prev = [], None
    for r in real:
        rate = None if prev in (None, 0) else round(r["users"] / prev, 3)
        out.append({"step": r["step"], "users": r["users"], "step_conversion": rate})
        prev = r["users"]
    return out


def compare(real, synthetic, tolerance=0.25):
    """Flag steps where synthetic pass-through differs from real step conversion by > tolerance."""
    rates = {r["step"]: r["step_conversion"] for r in step_rates(real)}
    notes = []
    for s in synthetic:
        syn = s["reached"] / s["of"] if s.get("of") else None
        real_rate = rates.get(s["step"])
        if syn is None or real_rate is None:
            notes.append({"step": s["step"], "status": "not-comparable"})
            continue
        gap = round(syn - real_rate, 3)
        status = "aligned" if abs(gap) <= tolerance else ("synthetic-too-optimistic" if gap > 0 else "synthetic-too-pessimistic")
        notes.append({"step": s["step"], "synthetic": round(syn, 3), "real": real_rate, "gap": gap, "status": status})
    return {"tolerance": tolerance, "steps": notes,
            "advice": "Adjust persona patience/give_up_when for steps marked too-optimistic; never report synthetic rates as real conversion."}
