# {Product} — Verification after improvement · {date}

- Baseline `{baseline_run_id}` (commit {a}) → candidate `{run_id}` (branch `pxd/{run_id}`, commit {b})
- Same personas/versions: {yes/no} · same device/browser/state: {yes/no} → comparable: {yes/no}
- Verdict: **{improved | mixed | no-change | regressed}** · score {s0} → {s1} ({delta}) · gate {g0} → {g1}

## Before / after
| Screen | Before | After |
| … | ![](screenshots/before/x.png) | ![](screenshots/after/x.png) |

## Findings
| Baseline finding | Status now | Evidence |
- Fixed (verified): …
- Persisting: …
- New: …
- Regressions: …
- Lost preserved positives: …

## Task success (synthetic, verified)
| Task | Before | After | Median efficiency before → after |

## Changes on the branch (commits, files, tests run with results)
## Iterations (what changed between loops and why)
## Not verified
## Next steps (user decisions: review branch, merge, release)
