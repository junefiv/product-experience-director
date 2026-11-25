# regression — re-test against a baseline (V3)

Input: `--baseline <run_id>` (default: the latest finished run for the same target).

1. `init-run` with `--baseline`. Reuse the baseline's personas (same IDs and versions) and scenarios exactly. Fresh agents, fresh state.
2. Re-run the baseline's synthetic tasks (all, or the ones the user names), uicheck / android_audit on the same screens, and the project's tests if any.
3. **evidence-qa-analyst**: verify, flags, merge, then `pxd.py regress <baseline>/findings.json <run>/findings.json` and `pxd.py compare-versions <baseline_dir> <run_dir> --out <run>/version-comparison.json`.
4. Verdict: improved / mixed / no-change / regressed (any new blocker or critical, a `FUNCTIONAL_REGRESSION`, or a lost preserved positive). If platform, device or account state differ, the runs are not comparable: say so.

Report: `verification-report.md`.
