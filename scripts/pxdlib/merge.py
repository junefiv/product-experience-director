"""Merge findings from several agents into one deduplicated list (root-cause clustering).

Two findings merge when they share a root_cause_cluster, or when they point at the same
`where` + same category and share at least one flag. The merged finding keeps the worst
severity, the strongest evidence status, the union of flags/personas/evidence, and records
`merged_from`. Positive findings never merge with problems.
"""
import re
from .taxonomy import SEVERITY_RANK

EVIDENCE_RANK = {"verified": 0, "observed": 1, "hypothesis": 2, "unverified": 3}
CONF_RANK = {"high": 0, "medium": 1, "low": 2}
LIST_FIELDS = ["flags", "affected_personas", "evidence_basis", "screenshot_refs", "browser_log_refs",
               "measurement_refs", "persona_quotes", "reproduction_steps", "design_reference",
               "implementation_scope", "acceptance_criteria", "regression_tests"]


def _norm(s):
    return re.sub(r"[^a-z0-9/#._-]+", " ", (s or "").lower()).strip()


def _key_match(a, b):
    if a.get("kind", "problem") != b.get("kind", "problem"):
        return False
    ca, cb = a.get("root_cause_cluster"), b.get("root_cause_cluster")
    if ca and cb:
        return ca == cb
    wa, wb = _norm(a.get("where")), _norm(b.get("where"))
    if not wa or wa != wb:
        return False
    return a["category"] == b["category"] and bool(set(a["flags"]) & set(b["flags"]))


def _combine(base, other):
    out = dict(base)
    for f in LIST_FIELDS:
        vals = list(base.get(f, []))
        for v in other.get(f, []):
            if v not in vals:
                vals.append(v)
        if vals:
            out[f] = vals
    out["severity"] = min(base["severity"], other["severity"], key=lambda s: SEVERITY_RANK[s])
    out["evidence_status"] = min(base["evidence_status"], other["evidence_status"], key=lambda s: EVIDENCE_RANK[s])
    out["confidence"] = min(base["confidence"], other["confidence"], key=lambda s: CONF_RANK[s])
    out["merged_from"] = base.get("merged_from", [base["finding_id"]]) + other.get("merged_from", [other["finding_id"]])
    for f in ["root_cause", "user_impact", "before", "proposed_after", "why", "expected_outcome", "actual_outcome", "root_cause_cluster"]:
        if not out.get(f) and other.get(f):
            out[f] = other[f]
    if out["evidence_status"] == "verified" or len({base["source_agent"], other["source_agent"]}) > 1:
        out["confidence"] = "high" if out["evidence_status"] in ("verified", "observed") else out["confidence"]
    return out


def merge(findings, run_id=None):
    """Return merged findings, renumbered PXD-001.. sorted by severity then evidence strength."""
    clusters = []
    for f in findings:
        for i, c in enumerate(clusters):
            if _key_match(c, f):
                clusters[i] = _combine(c, f)
                break
        else:
            clusters.append(dict(f))
    clusters.sort(key=lambda f: (f.get("kind") == "positive", SEVERITY_RANK[f["severity"]], EVIDENCE_RANK[f["evidence_status"]]))
    for i, c in enumerate(clusters, 1):
        if "merged_from" in c or c["finding_id"].startswith("WEAK"):
            c.setdefault("merged_from", [c["finding_id"]])
        c["finding_id"] = f"PXD-{i:03d}"
        if run_id:
            c["run_id"] = run_id
    return clusters
