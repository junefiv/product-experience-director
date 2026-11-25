# Seeded defects (answer key)

This demo exists to check that PXD finds real problems. **Never give this file to a synthetic-user agent.** The director compares PXD's findings with this list after a run (detection rate, false positives).

Serve it: `python -m http.server 8765 --directory examples/seeded-demo` → http://127.0.0.1:8765/

| ID | Where | Defect | Expected PXD flag(s) |
|---|---|---|---|
| D1 | index.html hero | Headline and copy say nothing about habits ("Elevate your everyday synergy") | VALUE_UNCLEAR |
| D2 | signup.html | Phone number and date of birth required before any value is shown | ONBOARDING_FRICTION, TRUST_DEFICIT, DELAYED_VALUE |
| D3 | signup.html | Errors are codes: "ERR_400", "ERR_422 validation_failed" | UNHELPFUL_ERROR |
| D4 | app.html header | The only way to add a habit is an unlabelled 22x22 px "⋯" button → "New entry" | DISCOVERABILITY, UNCLEAR_LABEL, ACCESSIBILITY_FAILURE (name, target size) |
| D5 | app.html form | "Saved ✓" toast appears even when the entry is dropped (reminder time empty or not HH:MM) | FALSE_SUCCESS, TASK_FAILED |
| D6 | all pages | `.muted` text #b9bcc6 on white / #f6f7fb, below 4.5:1 | ACCESSIBILITY_FAILURE (contrast) |
| D7 | app.html Insights | Stats table fixed at 420 px → horizontal overflow at 360 px | RESPONSIVE_BREAK |
| D8 | index.html | Generic purple-pink gradient hero, buzzword copy | AI_SLOP |
| P1 | app.html list | Checking a habit off is one 48 px tap with clear feedback | POSITIVE (preserve) |

Test credentials for synthetic users (fake, this app only): email `tester@example.test`, password `demo-pass-1`, phone `+155501000`, date of birth `1990-01-01`.
