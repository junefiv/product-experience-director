#!/usr/bin/env python3
"""PXD command-line tools. Stdlib only (Playwright needed only by runners/web).

  python pxd.py init-run --mode audit --depth quick --target URL --platform web [--root .]
  python pxd.py validate FILE --schema finding|persona|scenario|tester-run|evaluation|run
  python pxd.py flags --runs DIR_OR_JSON --scenarios scenarios.json --run-id ID --out FILE
  python pxd.py adapt-uicheck uicheck.json --run-id ID --out FILE [--shots a.png,b.png]
  python pxd.py adapt-android android-audit.json --run-id ID --out FILE
  python pxd.py merge A.json B.json ... --out findings.json [--run-id ID]
  python pxd.py verify-evidence findings.json --run-dir DIR [--write]
  python pxd.py score evaluation.json [--findings findings.json]
  python pxd.py backlog findings.json --out improvement-backlog.md
  python pxd.py regress BASE_RUN_DIR CAND_RUN_DIR [--retested PXD-003,PXD-007] [--out FILE]
  python pxd.py compare-versions RUN_DIR_A RUN_DIR_B [--retested IDS] [--out FILE]
  python pxd.py memory add --kind decision --text "..." [--refs PXD-001] [--run-id ID] [--root .]
  python pxd.py memory query [--kind K] [--text T] [--root .]
  python pxd.py calibrate --real funnel.csv --synthetic synthetic.json
  python pxd.py report RUN_DIR
"""
import argparse
import datetime as dt
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pxdlib import adapters, calibrate, flags, memory, merge, regression, score  # noqa: E402
from pxdlib.schema import validate_named  # noqa: E402

RUN_SUBDIRS = ["screenshots/before", "screenshots/after", "traces", "measurements", "testers", "prototypes", "reports"]


def _load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _dump(obj, path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _git(root, *args):
    try:
        return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, timeout=10).stdout.strip() or None
    except Exception:
        return None


MODES = ["discover", "persona", "simulate", "benchmark", "ux", "cx", "ui", "plan", "design", "compare", "audit", "improve", "regression", "full"]


def _modes(text):
    """'audit,cx' -> ['audit', 'cx']. The first one leads: it names the run."""
    modes = list(dict.fromkeys(m.strip() for m in text.split(",") if m.strip()))
    bad = [m for m in modes if m not in MODES]
    if bad or not modes:
        raise argparse.ArgumentTypeError(f"unknown mode {', '.join(bad) or '(empty)'}; choose from {', '.join(MODES)}")
    return modes


def cmd_init_run(a):
    root = Path(a.root).resolve()
    slug = re.sub(r"[^a-z0-9-]+", "-", a.mode[0]).strip("-")
    run_id = dt.datetime.now().strftime("%Y%m%d-%H%M-") + slug
    run_dir = root / ".pxd" / "runs" / run_id
    i = 2
    while run_dir.exists():
        run_id = dt.datetime.now().strftime("%Y%m%d-%H%M-") + f"{slug}-{i}"
        run_dir = root / ".pxd" / "runs" / run_id
        i += 1
    for d in RUN_SUBDIRS:
        (run_dir / d).mkdir(parents=True, exist_ok=True)
    manifest = {
        "run_id": run_id, "mode": a.mode[0], "modes": a.mode, "depth": a.depth,
        "started_at": dt.datetime.now().isoformat(timespec="seconds"), "finished_at": None,
        "target": a.target, "platform": a.platform, "service_version": a.version,
        "git_commit": _git(root, "rev-parse", "--short", "HEAD"), "device": a.device,
        "account_state": a.account_state, "agents": [], "baseline_run_id": a.baseline,
        "budget": {"quick": {"max_agents": 4, "max_steps_per_run": 15, "max_iterations": 1},
                   "standard": {"max_agents": 7, "max_steps_per_run": 25, "max_iterations": 2},
                   "deep": {"max_agents": 10, "max_steps_per_run": 40, "max_iterations": 3}}[a.depth],
        "unverified_scope": [], "notes": [],
    }
    _dump(manifest, run_dir / "manifest.json")
    print(run_dir)


def cmd_validate(a):
    data = _load(a.file)
    items = data if isinstance(data, list) else [data]
    bad = 0
    for i, item in enumerate(items):
        errs = validate_named(item, a.schema)
        if errs:
            bad += 1
            label = item.get("finding_id") or item.get("persona_id") or item.get("task_id") or f"#{i}"
            for e in errs:
                print(f"{label}: {e}")
    ids = [x.get("finding_id") for x in items if isinstance(x, dict) and "finding_id" in x]
    dupes = sorted({x for x in ids if ids.count(x) > 1})
    if dupes:
        bad += 1
        print("duplicate finding_id: " + ", ".join(dupes))
    print(f"{len(items) - bad}/{len(items)} valid ({a.schema})")
    sys.exit(1 if bad else 0)


def cmd_flags(a):
    p = Path(a.runs)
    runs = [_load(f) for f in sorted(p.glob("*.json"))] if p.is_dir() else _load(p)
    for r in runs:
        errs = validate_named(r, "tester-run")
        if errs:
            sys.exit(f"invalid tester run {r.get('task_id')}/{r.get('run')}: {errs[:3]}")
    sc = _load(a.scenarios)
    scenarios = {s["task_id"]: s for s in (sc if isinstance(sc, list) else sc["scenarios"])}
    found, weak, stats = flags.aggregate(runs, scenarios, a.run_id)
    _dump(found, a.out)
    _dump({"weak_signals": weak, "task_stats": stats}, Path(a.out).with_name("task-stats.json"))
    print(f"{len(found)} finding(s), {len(weak)} weak signal(s); stats -> task-stats.json")


def _run_relative(path):
    """Evidence refs are stored relative to the run directory (the nearest parent with manifest.json)."""
    p = Path(path).resolve()
    for parent in p.parents:
        if (parent / "manifest.json").exists():
            return p.relative_to(parent).as_posix()
    return Path(path).as_posix()


def cmd_adapt_uicheck(a):
    shots = [s for s in (a.shots or "").split(",") if s]
    out = adapters.from_uicheck(_load(a.file), a.run_id, _run_relative(a.file), shots)
    _dump(out, a.out)
    print(f"{len(out)} candidate(s) -> {a.out}")


def cmd_adapt_android(a):
    res = _load(a.file)
    if res.get("measurable") is False:
        print(f"not measured: {res.get('reason', '')} -> record this screen in unverified_scope")
    out = adapters.from_android_audit(res, a.run_id, _run_relative(a.file))
    _dump(out, a.out)
    print(f"{len(out)} candidate(s) -> {a.out}")


def cmd_merge(a):
    allf = []
    for f in a.files:
        allf += _load(f)
    out = merge.merge(allf, a.run_id)
    _dump(out, a.out)
    print(f"{len(allf)} in -> {len(out)} merged -> {a.out}")


def cmd_verify_evidence(a):
    """Every ref must exist on disk. Findings that claim observed/verified without an existing
    artefact are downgraded to 'unverified' (with --write). Nothing is ever upgraded here."""
    run_dir = Path(a.run_dir)
    findings = _load(a.file)
    problems = 0
    for f in findings:
        refs = f.get("screenshot_refs", []) + f.get("browser_log_refs", []) + f.get("measurement_refs", [])
        missing = []
        for r in refs:
            path = r.split("#")[0]
            if not path:
                continue
            cand = [Path(path)] if Path(path).is_absolute() else [run_dir / path]
            if not any(c.exists() for c in cand):
                missing.append(path)
        needs = f["evidence_status"] in ("verified", "observed")
        if needs and not refs and "expert-judgement" not in f["evidence_basis"] and "code-reading" not in f["evidence_basis"]:
            missing.append("(no refs at all)")
        if missing:
            problems += 1
            print(f"{f['finding_id']}: missing evidence {missing}")
            if a.write and needs:
                f["evidence_status"] = "unverified"
                f["status"] = "unverified" if f["status"] == "open" else f["status"]
    if a.write:
        _dump(findings, a.file)
    print(f"{len(findings) - problems}/{len(findings)} findings have all evidence on disk")
    sys.exit(1 if problems and not a.write else 0)


def cmd_score(a):
    ev = _load(a.file)
    errs = validate_named(ev, "evaluation")
    if errs:
        sys.exit("invalid evaluation: " + "; ".join(errs))
    res = score.weighted_score(ev)
    findings = _load(a.findings) if a.findings else []
    status, reasons = score.release_gate(findings, res)
    out = {"pxd_score": res, "native_scores": ev.get("native_scores", {}), "release_gate": status, "reasons": reasons}
    print(json.dumps(out, indent=2, ensure_ascii=False))


def cmd_backlog(a):
    findings = [f for f in _load(a.file) if f.get("kind", "problem") == "problem" and f["status"] not in ("verified-fixed", "wont-fix")]
    findings.sort(key=score.priority, reverse=True)
    lines = ["# Improvement backlog", "", "Priority = severity x evidence x reach x journey weight / sqrt(effort). See frameworks/scoring.md.", "",
             "| # | Finding | Severity | Evidence | Reach | Effort | Priority |", "|---|---|---|---|---|---|---|"]
    for i, f in enumerate(findings, 1):
        lines.append(f"| {i} | {f['finding_id']} {f['title']} | {f['severity']} | {f['evidence_status']} | {f.get('runs_affected', '-')} | {f.get('effort', 'M?')} | {score.priority(f)} |")
    Path(a.out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(findings)} item(s) -> {a.out}")


def _findings_and_ctx(path):
    p = Path(path)
    if p.is_dir():
        return (_load(p / "findings.json") if (p / "findings.json").exists() else []), regression.run_context(p)
    return _load(p), regression.run_context(p.parent)


def cmd_regress(a):
    base, _ = _findings_and_ctx(a.base)
    cand, ctx = _findings_and_ctx(a.cand)
    ids = [x for x in (a.retested or "").split(",") if x]
    out = regression.diff(base, cand, ctx, ids)
    if a.out:
        _dump(out, a.out)
    print(json.dumps(out, indent=2, ensure_ascii=False))


def _run_bundle(run_dir):
    d = Path(run_dir)
    b = {"manifest": _load(d / "manifest.json"), "findings": _load(d / "findings.json") if (d / "findings.json").exists() else []}
    if (d / "evaluation.json").exists():
        b["score"] = score.weighted_score(_load(d / "evaluation.json"))
    if (d / "task-stats.json").exists():
        b["task_stats"] = _load(d / "task-stats.json").get("task_stats", {})
    return b


def cmd_compare_versions(a):
    ids = [x for x in (a.retested or "").split(",") if x]
    out = regression.compare_versions(_run_bundle(a.a), _run_bundle(a.b), regression.run_context(a.b), ids)
    if a.out:
        _dump(out, a.out)
    print(json.dumps(out, indent=2, ensure_ascii=False))


def cmd_memory(a):
    if a.action == "add":
        rec = memory.add(a.root, a.kind, a.text, [r for r in (a.refs or "").split(",") if r], a.run_id,
                         [t for t in (a.tags or "").split(",") if t])
        print(json.dumps(rec, ensure_ascii=False))
    else:
        for r in memory.query(a.root, a.kind, a.tag, a.text):
            print(json.dumps(r, ensure_ascii=False))


def cmd_calibrate(a):
    print(json.dumps(calibrate.compare(calibrate.load_real(a.real), _load(a.synthetic), a.tolerance), indent=2, ensure_ascii=False))


def cmd_report(a):
    d = Path(a.run_dir)
    m = _load(d / "manifest.json")
    findings = _load(d / "findings.json") if (d / "findings.json").exists() else []
    problems = [f for f in findings if f.get("kind", "problem") == "problem"]
    positives = [f for f in findings if f.get("kind") == "positive"]
    sc = score.weighted_score(_load(d / "evaluation.json")) if (d / "evaluation.json").exists() else None
    gate, reasons = score.release_gate(findings, sc)
    by_sev = {}
    for f in problems:
        by_sev.setdefault(f["severity"], []).append(f)
    ev_count = {}
    for f in findings:
        ev_count[f["evidence_status"]] = ev_count.get(f["evidence_status"], 0) + 1
    L = [f"# PXD {' + '.join(m.get('modes') or [m['mode']])} report: {m['target']}", "",
         f"- Run: `{m['run_id']}` · depth {m['depth']} · platform {m['platform']} · commit {m.get('git_commit') or 'n/a'}",
         f"- Agents: {', '.join(m['agents']) or 'n/a'}",
         f"- Release gate: **{gate}**" + (f" ({'; '.join(reasons)})" if reasons else ""),
         f"- PXD score: {sc['score'] if sc and sc['score'] is not None else 'not scored'}" + (f" (partial, missing: {', '.join(sc['missing_areas'])})" if sc and not sc['complete'] else ""),
         f"- Evidence: " + ", ".join(f"{k} {v}" for k, v in sorted(ev_count.items())), "",
         "> Synthetic-user results are hypotheses about real users, not measured customer behaviour.", ""]
    for sev in ["blocker", "critical", "major", "minor", "polish"]:
        if sev in by_sev:
            L.append(f"## {sev.title()} ({len(by_sev[sev])})")
            for f in by_sev[sev]:
                L.append(f"- **{f['finding_id']}** {f['title']} — `{', '.join(f['flags'])}` · {f['evidence_status']} · {f.get('where', '')}")
            L.append("")
    if positives:
        L.append(f"## Keep (positive findings, {len(positives)})")
        L += [f"- {p['finding_id']} {p['title']}" for p in positives]
        L.append("")
    if m.get("unverified_scope"):
        L.append("## Not verified in this run")
        L += [f"- {u}" for u in m["unverified_scope"]]
    (d / "reports").mkdir(exist_ok=True)
    out = d / "reports" / "executive-summary.md"
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description="PXD tools")
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("init-run")
    s.add_argument("--mode", required=True, type=_modes, help="one mode, or several separated by commas, widest first")
    s.add_argument("--depth", default="standard", choices=["quick", "standard", "deep"])
    s.add_argument("--target", required=True)
    s.add_argument("--platform", required=True, choices=["web", "android", "static-html", "screenshots"])
    s.add_argument("--root", default=".")
    s.add_argument("--version")
    s.add_argument("--device")
    s.add_argument("--account-state")
    s.add_argument("--baseline")
    s.set_defaults(fn=cmd_init_run)

    s = sub.add_parser("validate"); s.add_argument("file"); s.add_argument("--schema", default="finding"); s.set_defaults(fn=cmd_validate)
    s = sub.add_parser("flags"); s.add_argument("--runs", required=True); s.add_argument("--scenarios", required=True); s.add_argument("--run-id", required=True); s.add_argument("--out", required=True); s.set_defaults(fn=cmd_flags)
    s = sub.add_parser("adapt-uicheck"); s.add_argument("file"); s.add_argument("--run-id", required=True); s.add_argument("--out", required=True); s.add_argument("--shots"); s.set_defaults(fn=cmd_adapt_uicheck)
    s = sub.add_parser("adapt-android"); s.add_argument("file"); s.add_argument("--run-id", required=True); s.add_argument("--out", required=True); s.set_defaults(fn=cmd_adapt_android)
    s = sub.add_parser("merge"); s.add_argument("files", nargs="+"); s.add_argument("--out", required=True); s.add_argument("--run-id"); s.set_defaults(fn=cmd_merge)
    s = sub.add_parser("verify-evidence"); s.add_argument("file"); s.add_argument("--run-dir", required=True); s.add_argument("--write", action="store_true"); s.set_defaults(fn=cmd_verify_evidence)
    s = sub.add_parser("score"); s.add_argument("file"); s.add_argument("--findings"); s.set_defaults(fn=cmd_score)
    s = sub.add_parser("backlog"); s.add_argument("file"); s.add_argument("--out", required=True); s.set_defaults(fn=cmd_backlog)
    s = sub.add_parser("regress", help="BASE and CAND are run dirs (or findings.json inside them)"); s.add_argument("base"); s.add_argument("cand"); s.add_argument("--retested", help="baseline finding IDs re-checked by hand, comma-separated"); s.add_argument("--out"); s.set_defaults(fn=cmd_regress)
    s = sub.add_parser("compare-versions"); s.add_argument("a"); s.add_argument("b"); s.add_argument("--retested"); s.add_argument("--out"); s.set_defaults(fn=cmd_compare_versions)
    s = sub.add_parser("memory"); s.add_argument("action", choices=["add", "query"]); s.add_argument("--kind"); s.add_argument("--text"); s.add_argument("--refs"); s.add_argument("--run-id"); s.add_argument("--tags"); s.add_argument("--tag"); s.add_argument("--root", default="."); s.set_defaults(fn=cmd_memory)
    s = sub.add_parser("calibrate"); s.add_argument("--real", required=True); s.add_argument("--synthetic", required=True); s.add_argument("--tolerance", type=float, default=0.25); s.set_defaults(fn=cmd_calibrate)
    s = sub.add_parser("report"); s.add_argument("run_dir"); s.set_defaults(fn=cmd_report)

    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    main()
