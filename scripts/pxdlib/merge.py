"""Merge findings from several agents into one deduplicated list (root-cause clustering).

Two findings merge when they share a root_cause_cluster, or when they point at the same
`where` + same category and share at least one flag, or (findings from different agents often
disagree on category) when they share a flag, rest on the same evidence (the same measurement,
or mostly the same screenshots) and their titles describe the same thing. Explicit, different
clusters never merge. The merged finding keeps the worst
severity, the strongest evidence status, the union of flags/personas/evidence, and records
`merged_from`. Positive findings never merge with problems.
"""
import re
from .taxonomy import SEVERITY_RANK

TITLE_MATCH = 0.13
EVIDENCE_RANK = {"verified": 0, "observed": 1, "hypothesis": 2, "unverified": 3}
CONF_RANK = {"high": 0, "medium": 1, "low": 2}
LIST_FIELDS = ["flags", "affected_personas", "evidence_basis", "screenshot_refs", "browser_log_refs",
               "measurement_refs", "persona_quotes", "reproduction_steps", "design_reference",
               "implementation_scope", "acceptance_criteria", "regression_tests"]


def _norm(s):
    # \w keeps Hangul and other scripts: an ASCII-only filter turned Korean `where` text into ""
    return re.sub(r"[^\w/#.-]+", " ", (s or "").lower()).strip()


def _bigrams(s):
    t = re.sub(r"[\W_]+", "", (s or "").lower())
    return {t[i:i + 2] for i in range(len(t) - 1)} or ({t} if t else set())


def _similar(a, b):
    """Character-bigram Jaccard: works for Korean, where word splitting does not."""
    x, y = _bigrams(a), _bigrams(b)
    return len(x & y) / len(x | y) if x and y else 0.0


def _refs(f, key):
    return {r.split("#")[0] for r in f.get(key, []) if r}


def _same_evidence(a, b):
    if _refs(a, "measurement_refs") & _refs(b, "measurement_refs"):
        return "measurement"
    sa, sb = _refs(a, "screenshot_refs"), _refs(b, "screenshot_refs")
    if sa and sb and len(sa & sb) / min(len(sa), len(sb)) >= 0.5:
        return "screenshots"
    return None


def _key_match(a, b):
    if a.get("kind", "problem") != b.get("kind", "problem"):
        return False
    ca, cb = a.get("root_cause_cluster"), b.get("root_cause_cluster")
    if ca and cb:
        return ca == cb
    shared_flag = bool(set(a["flags"]) & set(b["flags"]))
    wa, wb = _norm(a.get("where")), _norm(b.get("where"))
    if wa and wa == wb and a["category"] == b["category"] and shared_flag:
        return True
    if not shared_flag:
        return False
    evidence = _same_evidence(a, b)
    if not evidence:
        return False
    # A screen holds many problems; shared evidence alone is not enough, the titles must agree.
    # Calibrated on a real Korean audit: true duplicates scored 0.16-0.35, distinct problems on
    # the same screenshots at most 0.10. `where` text was not discriminating and is not used.
    return _similar(a.get("title"), b.get("title")) >= TITLE_MATCH


AUTO_TITLE = re.compile(r" on task '[^']*'$|^[A-Z][^:]*: \d+ candidate\(s\)")


def _title_rank(f):
    """Lower is better: human-written titles beat generated ones, then worse severity wins."""
    return (bool(AUTO_TITLE.search(f.get("title", ""))), SEVERITY_RANK[f["severity"]])


def _origin(f):
    return f.get("merged_from") or [f"{f['source_agent']}:{f['finding_id']}"]


def _combine(base, other):
    out = dict(base)
    if _title_rank(other) < _title_rank(base):
        for k in ("title", "where", "before", "proposed_after", "why", "root_cause"):
            if other.get(k):
                out[k] = other[k]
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
    out["merged_from"] = list(dict.fromkeys(_origin(base) + _origin(other)))
    for f in ["root_cause", "user_impact", "before", "proposed_after", "why", "expected_outcome", "actual_outcome",
              "root_cause_cluster", "effort", "journey_stage", "where", "task_id", "runs_affected", "business_impact_hypothesis"]:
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
        c.setdefault("merged_from", _origin(c))
        c["finding_id"] = f"PXD-{i:03d}"
        if run_id:
            c["run_id"] = run_id
    return clusters
