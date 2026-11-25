"""Adapters: convert upstream / runner outputs into PXD candidate findings.

- uicheck (EnchStyle/ui-ux-audit-skill, MIT) JSON  -> UI/QA candidates
- android_audit (PXD runners/android) JSON          -> UI/QA candidates
- design-review style score block                   -> evaluation native score

Candidates come out with status 'unverified' and confidence 'medium': the measuring script
found them, but the ui-quality-auditor must confirm each on the screenshots (uicheck's own rule:
"Candidates are not findings").
"""

import json

UICHECK_MAP = {
    "contrast": ("ACCESSIBILITY_FAILURE", "QA", "critical", "WCAG 2.2 SC 1.4.3 (contrast minimum)"),
    "targets": ("ACCESSIBILITY_FAILURE", "QA", "major", "WCAG 2.2 SC 2.5.8 (target size minimum)"),
    "names": ("ACCESSIBILITY_FAILURE", "QA", "critical", "WCAG 2.2 SC 4.1.2 (name, role, value)"),
    "focus_invisible": ("ACCESSIBILITY_FAILURE", "QA", "major", "WCAG 2.2 SC 2.4.7 (focus visible)"),
    "headings": ("ACCESSIBILITY_FAILURE", "QA", "minor", "WCAG 2.2 SC 1.3.1 (info and relationships)"),
    "media": ("RESPONSIVE_BREAK", "QA", "minor", "Layout shift: media without dimensions"),
    "small_text": ("TYPOGRAPHY_ISSUE", "UI", "minor", "Text under 12px"),
    "widows": ("TYPOGRAPHY_ISSUE", "UI", "polish", "Single-word last lines"),
    "grid_orphans": ("SPACING_INCONSISTENCY", "UI", "polish", "Orphan item in grid row"),
    "card_rows": ("SPACING_INCONSISTENCY", "UI", "minor", "Card parts misaligned"),
    "baselines": ("SPACING_INCONSISTENCY", "UI", "polish", "Tile values off baseline"),
    "control_heights": ("DESIGN_SYSTEM_DRIFT", "UI", "minor", "Adjacent controls differ in height"),
    "nested_radius": ("DESIGN_SYSTEM_DRIFT", "UI", "polish", "Nested radius mismatch"),
    "near_miss_edges": ("SPACING_INCONSISTENCY", "UI", "polish", "Near-miss alignment"),
    "pad_asymmetry": ("SPACING_INCONSISTENCY", "UI", "polish", "Asymmetric padding"),
    "ratios": ("DESIGN_SYSTEM_DRIFT", "UI", "polish", "Mixed media aspect ratios"),
    "icon_sizes": ("DESIGN_SYSTEM_DRIFT", "UI", "polish", "Icon sizes differ in sibling controls"),
    "heading_prox": ("VISUAL_HIERARCHY", "UI", "minor", "Heading closer to previous block"),
    "gutters": ("SPACING_INCONSISTENCY", "UI", "polish", "Uneven gutters"),
    "chip_heights": ("DESIGN_SYSTEM_DRIFT", "UI", "polish", "Chip heights differ"),
    "table_align": ("VISUAL_HIERARCHY", "UI", "minor", "Table numeric alignment"),
    "table_sticky": ("VISUAL_HIERARCHY", "UI", "polish", "Table header not sticky"),
}


def _candidate(run_id, n, key, items, where, widths, ref, measurement_ref, method):
    flag, cat, sev, design_ref = UICHECK_MAP.get(key, ("DESIGN_SYSTEM_DRIFT", "UI", "minor", key))
    if key == "targets" and any(i.get("hard") for i in items if isinstance(i, dict)):
        sev = "critical"
    return {
        "finding_id": f"PXD-{n:03d}",
        "run_id": run_id,
        "title": f"{design_ref}: {len(items)} candidate(s) ({key})",
        "kind": "problem",
        "source_agent": "ui-quality-auditor",
        "source_method": method,
        "category": cat,
        "flags": [flag],
        "severity": sev,
        "confidence": "medium",
        "evidence_status": "unverified",
        "evidence_basis": ["measurement"],
        "where": where,
        "actual_outcome": f"{key}: {len(items)} item(s) at widths {','.join(str(w) for w in widths)}",
        "measurement_refs": [f"{measurement_ref}#{key}"],
        "screenshot_refs": ref,
        "design_reference": [design_ref],
        "status": "unverified",
    }


def from_uicheck(res, run_id, measurement_ref, shots=(), start_id=1):
    by_key = {}
    for w, r in res.get("viewports", {}).items():
        ov = r.get("overflow", {})
        if ov.get("overflow_px", 0) > 0:
            by_key.setdefault("overflow", {"items": [], "widths": set()})
            by_key["overflow"]["items"].append(ov)
            by_key["overflow"]["widths"].add(int(w))
        for k in list(UICHECK_MAP):
            items = r.get(k) or []
            if items:
                slot = by_key.setdefault(k, {"items": [], "widths": set(), "seen": set()})
                for it in items:  # the same element measured at several widths counts once
                    sig = json.dumps(it, sort_keys=True, ensure_ascii=False)
                    if sig not in slot["seen"]:
                        slot["seen"].add(sig)
                        slot["items"].append(it)
                slot["widths"].add(int(w))
    out, n = [], start_id
    for k, slot in by_key.items():
        if k == "overflow":
            out.append({
                "finding_id": f"PXD-{n:03d}", "run_id": run_id,
                "title": "Horizontal overflow (page wider than viewport)",
                "kind": "problem", "source_agent": "ui-quality-auditor", "source_method": "uicheck-measure",
                "category": "QA", "flags": ["RESPONSIVE_BREAK"], "severity": "major", "confidence": "high",
                "evidence_status": "observed", "evidence_basis": ["measurement"], "where": res.get("page", ""),
                "actual_outcome": "; ".join(f"{i['overflow_px']}px at {i['viewport']}" for i in slot["items"]),
                "measurement_refs": [f"{measurement_ref}#overflow"], "screenshot_refs": list(shots),
                "status": "unverified"})
        else:
            out.append(_candidate(run_id, n, k, slot["items"], res.get("page", ""), sorted(slot["widths"]),
                                  list(shots), measurement_ref, "uicheck-measure"))
        n += 1
    return out


def from_android_audit(res, run_id, measurement_ref, start_id=1):
    """res = output of runners/android/android_audit.py. A screen that could not be measured
    yields no candidates (its checks are empty); the caller records it as not verified."""
    out, n = [], start_id
    screen = res.get("screen", "android")
    checks = res.get("checks", {})
    spec = {
        "small_targets": ("ACCESSIBILITY_FAILURE", "QA", "major", "Android: touch target under 48dp (Material) / WCAG 2.2 SC 2.5.8"),
        "unlabelled_controls": ("ACCESSIBILITY_FAILURE", "QA", "critical", "Android: clickable without text or content-desc (TalkBack) / WCAG 4.1.2"),
        "offscreen_text": ("RESPONSIVE_BREAK", "QA", "major", "Android: text node cut off by the screen edge"),
        "overlapping_clickables": ("RESPONSIVE_BREAK", "QA", "minor", "Android: overlapping clickable bounds"),
    }
    for key, items in checks.items():
        if not items or key not in spec:
            continue
        flag, cat, sev, ref = spec[key]
        out.append({
            "finding_id": f"PXD-{n:03d}", "run_id": run_id,
            "title": f"{ref}: {len(items)} candidate(s)",
            "kind": "problem", "source_agent": "ui-quality-auditor", "source_method": "android-measure",
            "category": cat, "flags": [flag], "severity": sev, "confidence": "medium",
            "evidence_status": "unverified", "evidence_basis": ["measurement"], "where": screen,
            "actual_outcome": "; ".join(_describe(i) for i in items[:8]),
            "measurement_refs": [f"{measurement_ref}#{key}"],
            "screenshot_refs": [res["screenshot"]] if res.get("screenshot") else [],
            "design_reference": [ref], "status": "unverified"})
        n += 1
    return out


def _describe(i):
    label = i.get("text") or i.get("desc") or i.get("id") or i.get("class", "")
    return f"{label} {i.get('bounds', '')} {i.get('dp', '')}".strip()
