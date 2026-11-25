# improve — closed-loop improvement (V3)

audit → verify → plan → design → validate → **approval** → implement on a branch → re-test → repeat (max iterations by depth).

1. **Baseline**: run `audit` at the requested depth, or reuse a finished run on the same commit that is at most 7 days old (`--baseline <id>`). Capture as-is screenshots of every screen in scope.
2. **Plan**: the `plan` workflow. Scope = top backlog items that are verified or observed (default at most 5 for quick, 8 standard, 12 deep).
3. **Design**: the `design` workflow for items that change UI. Copy-only changes and bug fixes may skip prototypes but still need an after-screenshot later.
4. **Approval gate**: stop and show the user the findings in scope, the chosen alternative per topic with screenshots, the files and modules likely touched, what will not be touched (backend, data, pricing, legal), and the branch name. Wait for an explicit yes, and record the approval text in `manifest.notes`.
5. **Implement**: implementation-agent on `pxd/<run_id>` (or a worktree), small commits, build + tests, after-screenshots, `changes.md`.
6. **Re-test under the same conditions as the baseline**: a new run with `--baseline <baseline_id>`, same personas and scenarios (fresh agents), uicheck / android_audit on changed screens, the project's tests. evidence-qa-analyst runs `pxd.py regress` and `compare-versions`. A finding becomes `verified-fixed` only when the re-test shows it gone, with evidence.
7. **Loop**: if a targeted finding persists or a regression appeared, and iterations are below the maximum, analyse why (wrong cause? wrong design?) and go back to step 2 or 3 for those items only. Otherwise stop.
8. **Report** `verification-report.md` (`templates/verification-report.md`): before/after screenshots; fixed / persisting / new / regressed; score and task-success deltas; commits on the branch; what was not verified; next steps. Leave the branch for the user to review. Never push or merge.

Stop conditions: all scoped findings verified-fixed; maximum iterations reached; a regression that cannot be fixed within scope; the build broken twice in a row; the user says stop.
