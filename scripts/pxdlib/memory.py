"""UX memory: an append-only decision log per project (.pxd/memory/decisions.jsonl).

Stores *operating knowledge* (what was decided, why, which findings, which run) — never
answer paths for synthetic users. `for_tester()` deliberately returns nothing: blind testers
must not receive prior runs (Blind Context Isolation).
"""
import json
import time
from pathlib import Path

KINDS = {"decision", "preserve", "rejected-alternative", "known-limitation", "calibration"}


def _file(root):
    p = Path(root) / ".pxd" / "memory" / "decisions.jsonl"
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def add(root, kind, text, finding_refs=(), run_id=None, tags=()):
    if kind not in KINDS:
        raise ValueError(f"kind must be one of {sorted(KINDS)}")
    rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "kind": kind, "text": text,
           "finding_refs": list(finding_refs), "run_id": run_id, "tags": list(tags)}
    with _file(root).open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec


def query(root, kind=None, tag=None, text=None):
    p = _file(root)
    if not p.exists():
        return []
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        if kind and r["kind"] != kind:
            continue
        if tag and tag not in r.get("tags", []):
            continue
        if text and text.lower() not in r["text"].lower():
            continue
        out.append(r)
    return out


def for_tester(root):
    """Blind testers get no memory. Kept as an explicit function so the rule is testable."""
    return []
