# Dogfood: `/pxd audit` (quick) on the seeded-defect demo

Later, the findings below were fixed and tested again: `examples/dogfood-run/v4-improve/`.

Run: `examples/dogfood-run/20261125-0921-audit/` (copied from `.pxd/runs/` so it can be read in the repo).
Date: 2026-11-25. Target: `examples/seeded-demo` served on `http://127.0.0.1:8765/`.

## Why the demo, not a real Android app
No Android device was connected (`adb devices` listed none), so the Android path could not be exercised end to end. The adb MCP server and `android_audit.py` were tested with the protocol test and an offline uiautomator fixture only. A real phone was tested later, for 3.0.1; see `docs/FINAL_REPORT.md`.

## How the run was executed (and what that means)
- The plugin was installed and validated in an isolated Claude Code config (see the final report), but **this build session itself did not have the plugin's agents or MCP servers loaded**. The director steps were therefore performed by hand following `skills/pxd/SKILL.md` and `workflows/audit.md`, with the real PXD CLI (`init-run`, `flags`, `adapt-uicheck`, `merge`, `verify-evidence`, `validate`, `score`, `backlog`, `report`, `memory`).
- The five synthetic-user runs were **real, independent subagents** (Sonnet) given only the tester brief and told to use only the built-in browser. Isolation was by instruction, not by `tools:` frontmatter as in the installed plugin.
- Measurement was real (vendored uicheck at 360/768/1280, plus `render.py` state captures).
- Expert findings and confirmations were written by the director, **who knew the answer key**. They do not count as independent detection.

## Detection against the answer key (`examples/seeded-demo/SEEDED_DEFECTS.md`)

| Defect | Found? | By what, independently of the key? |
|---|---|---|
| D1 value unclear on landing | yes | synthetic users 3/3 (all quoted the headline) |
| D2 phone + birth date before value | yes | synthetic users: Jong-su gave up on it, Dana questioned it |
| D3 error codes | yes | synthetic user Dana (weak signal 1/3) + reproduced by evidence-QA |
| D4 hidden 22 px "⋯" add action | yes | synthetic users 2/2 hesitated on it + uicheck target measurement (22x22, hard floor) |
| D5 false "Saved ✓" | yes, **but not by testers** | both testers typed valid times; found only by the director's edge-case reproduction |
| D6 low-contrast text | yes | uicheck contrast measurement (1.77-1.9:1) |
| D7 Insights overflow at 360 px | yes | `render.py` state capture measured 91 px overflow (the director chose to open Insights) |
| D8 AI-slop hero | yes, not independently | director's design review only |
| P1 good check-off control | yes (positive) | uicheck found no issue on it; director review |

Independent detection (synthetic or measured, no key): D1, D2, D3, D4, D6, and D7 with a director-chosen state. D5 and D8 came only from the director.

## Unplanned, real findings
- **The test data was wrong.** The phone number in the tester brief (`+15550100`, 8 digits) fails the demo's own 9-15 digit rule. Every new-user run that filled the form hit `ERR_422`. The run surfaced it, and evidence-QA reproduced it. The answer key now gives a valid number.
- **PXD tool bugs caught by the dogfood, fixed and covered by tests:**
  1. The vendored uicheck crashes writing JSON on non-UTF-8 Windows (cp949). Fixed by the `runners/web/uicheck.py` wrapper (`-X utf8`). The vendored file stays unmodified.
  2. `runs_affected` counted distinct run numbers, so three personas' run 1 showed as `1/3` instead of `3/3`.
  3. A merged cluster kept a generated title ("Hesitation on task …") instead of the expert's.
  4. `merged_from` had duplicate IDs across source files.
  5. The same uicheck item was counted once per viewport width.
  6. An unverified measurement candidate blocked the release gate. Now it makes the gate conditional and is listed "to verify".
  7. Merge dropped `effort` and `journey_stage` from the absorbed finding.
  8. Adapters stored measurement refs relative to the working directory instead of the run, so they broke when the run moved. Also, `verify-evidence` accepted cwd-relative files.
  9. In the V3 check (`examples/dogfood-run/v3-regression/`), `regress` counted every finding missing from a narrower re-test as **fixed**, including one that was never fixed. Now it is "not re-tested" unless the evidence was re-produced.
  10. `regress` failed to match the same element across different host:port URLs.

## Protocol lesson applied
Testers on a browser that cannot save files leave no final-state evidence, so their success stays `verified_success: null` (2 runs here). With the installed plugin this does not happen: the Playwright MCP and the Android MCP both write screenshots to disk. The workflows now say to verify success from the tester's final screenshot.

## Result of the run
Release gate **blocked** (4 evidence-backed blockers). PXD score 38.2, **partial** (UX, UI and accessibility only). Native scores: ui-audit 50/100, design-review 1/4. Backlog top 3: visible "+ Add habit" button, say "habit tracker" on the landing page, fix the `.muted` contrast.
