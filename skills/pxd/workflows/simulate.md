# simulate — blind synthetic-user testing (V1)

1. Load personas and scenarios from `.pxd/personas/`, or run `persona` first.
2. For each persona x task x run, spawn a **fresh** `synthetic-user` agent with only the tester brief (`templates/tester-brief.md`). Run in parallel up to the depth budget. A persona never sees its own earlier runs.
3. Save each returned JSON verbatim to `testers/<task>-<persona>-r<n>.json`. If an agent returns invalid JSON, keep the raw text as `testers/<...>.raw.txt`, record the run as a tooling failure (not a product failure) and do not count it.
4. evidence-qa-analyst sets `verified_success` for every run from evidence on disk (the tester's final screenshot, or state the director can inspect); a run with no final-state evidence stays `null` with a `verification_note`, then `pxd.py flags --runs <run>/testers --scenarios <run>/personas/test-scenarios.json --run-id <id> --out <run>/findings-synthetic.json` (also writes `task-stats.json`).
5. Report `reports/simulation-report.md`: per task verified success rate, median efficiency, where people got stuck (quote `where_i_expected_it`), emotions, `value_understood` per persona, weak signals. Label all quotes "synthetic participant".

Test types
- **first-impression**: at most 5 steps, then answer "what is this for, and would you continue?"
- **goal-driven**: the scenario goal.
- **exploratory**: no goal, 10 steps, list what you found and what you could do here.
- **stress-context**: the persona constraint goes in the brief (one hand, 30 seconds, noisy room).
- **error-recovery**: the scenario seeds a wrong input or a dead end.
- **return-user**: persona `state: returning-user` with an existing test account.
- **edge-case-data**: long names, empty lists, zero balance, slow network (web: throttling is a director setting, not a tester tool).
