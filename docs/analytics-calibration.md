# Analytics calibration (V3)

PXD never calls analytics APIs and never needs your analytics credentials. You export a funnel. PXD compares it with what synthetic personas did, and tells you where the personas look too optimistic or too pessimistic so you can tune them (patience, `give_up_when`).

## 1. Neutral funnel format

CSV (`step,users`) or JSON (`[{"step": "...", "users": N}]`), in funnel order. Step names must match PXD journey stages or your scenario task IDs:

```csv
step,users
onboarding,1000
activation,420
retention,180
```

## 2. Where to export it

| Tool | Export |
|---|---|
| **GA4** | Explore → Funnel exploration → steps = your events (e.g. `sign_up`, `first_habit_added`) → Export → CSV. Keep the step name and "Active users" columns, renamed to `step,users`. |
| **PostHog** | Insights → Funnel → steps → "Export" (CSV), or the API `GET /api/projects/:id/insights/funnel/` and map each step's `name` and `count`. |
| **Microsoft Clarity** | Clarity has no funnels. Use Smart events + Dashboard → export the sessions that reached each event, or use its funnel-like "Recordings filtered by event" counts per step. |
| **Anything else** | Any tool that counts users reaching each step. |

## 3. Synthetic side

From a run's `task-stats.json` or journey table, write:

```json
[{"step": "onboarding", "reached": 3, "of": 3}, {"step": "activation", "reached": 1, "of": 3}]
```

## 4. Compare

```text
python scripts/pxd.py calibrate --real funnel.csv --synthetic synthetic.json [--tolerance 0.25]
```

Each step comes back `aligned`, `synthetic-too-optimistic`, `synthetic-too-pessimistic` or `not-comparable`. The first step has no step conversion, so it is always not comparable. Record what you change:

```text
python scripts/pxd.py memory add --kind calibration --text "Lowered patience of P-busy for onboarding: synthetic 100% vs real 42%"
```

Rules: three synthetic personas are not a sample. Never report a synthetic pass rate as a conversion rate. Calibration changes personas; it does not "correct" real numbers.
