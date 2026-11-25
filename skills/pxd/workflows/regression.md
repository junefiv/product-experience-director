# regression — re-test against a baseline (V3)

Input: `--baseline <run_id>` (default: the latest finished run for the same target).

1. `init-run` with `--baseline`. Reuse the baseline's personas (same IDs and versions) and scenarios exactly. Fresh agents, fresh state.
2. Re-run the baseline's synthetic tasks (all, or the ones the user names), uicheck / android_audit on the same screens, and the project's tests if any.
3. **evidence-qa-analyst**: verify, flags, merge, then `pxd.py regress <baseline_dir> <run_dir> [--retested IDs]` and `pxd.py compare-versions <baseline_dir> <run_dir> [--retested IDs] --out <run>/version-comparison.json`. A baseline finding missing from this run counts as fixed only if this run re-produced its evidence (same measurement file, same synthetic task) or you re-checked it by hand and pass its ID in `--retested`; everything else is reported as **not re-tested**.
4. Verdict: improved / mixed / no-change / regressed (any new blocker or critical, a `FUNCTIONAL_REGRESSION`, or a lost preserved positive). If platform, device or account state differ, the runs are not comparable: say so.

Report: `verification-report.md`.
