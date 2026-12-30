# Improving the demo app: 0 of 3 to 3 of 3

Date: 2026-12-30. Baseline: [`20261125-0921-audit`](../20261125-0921-audit/). Start: `examples/seeded-demo`. Result: [`app/`](app/).

| | Original | After round 1 | After round 2 |
|---|---|---|---|
| New testers who added a habit | 0 of 3 | 1 of 3 | **3 of 3** |
| Ease, 1 to 5 (Mina, Jong-su, Dana) | 1, 2, 1 | 3, 2, 2 | 5, 5, 5 |
| Horizontal overflow at 360 px | 91 px (Insights) | 0 px | 0 px |
| Tap targets under 44 px on the measured pages | yes | 0 | 0 |

## What changed

| Finding | Fix |
|---|---|
| The landing page never says it is a habit tracker | A headline that says so, with an example list |
| Phone number and birth date before any value | No account to start. The optional account asks for email and password only |
| The only add button is an unlabelled 22 px "⋯" | A full-width "+ Add habit" button |
| "Saved ✓" when nothing was saved | The habit appears in the list. A missing name gets a message next to the field |
| Error codes (`ERR_422`) | Plain messages next to each field |
| Grey text with low contrast, table too wide | Darker text, and a list that fits the screen |
| **Found in round 1:** testers got stuck in the time field, and "Add your first habit" opened an empty list | A time with − and + buttons, presets and "No reminder". The button opens the form directly |

## How it was run

- The steps of `skills/pxd/workflows/improve.md` were carried out by hand in a Claude Code session, not with one `/pxd improve` command. The same assistant planned and wrote the fixes, and knew the planted defects.
- Each round used three new subagents (Sonnet) with the same personas and goal as the baseline. They saw screenshots only and were not told about earlier runs or changes. The isolation was by instruction, not by tool restriction.
- Success was checked in the final screenshot of each session (`screenshots/`).
- Pages were measured with `runners/web/uicheck.py` at 360, 768 and 1280 px (`measurements/`).

## Limits

- Three AI personas, one run each. This does not predict how real people behave.
- The testers used a different phone tool from the baseline testers. In round 1, part of the time field trouble may come from that tool, which could not open the browser's own time picker.
- In the baseline, Dana's test phone number was too short for the form, so the error she could not solve was partly caused by our test data.
- All three testers in round 2 asked how the reminder would reach them. The demo stores a reminder time but does not send reminders.

`testers/` holds the full reports, including every tap.
