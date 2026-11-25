# Scoring, release gate and priority

## PXD Product Experience Score (0-100)
| Area | Weight | What it covers |
|---|---|---|
| product_value | 20 | need, value proposition, differentiation |
| ux | 25 | intuitiveness, efficiency, task success, error recovery |
| cx | 20 | onboarding, activation, trust, retention, conversion |
| ui | 20 | layout, aesthetics, consistency, brand |
| accessibility | 10 | legibility, contrast, targets, labels, keyboard / TalkBack |
| resilience | 5 | states, responsive, recovery, regressions |

- Each area gets a 0-100 score **with rationale and finding refs**, or `null` if not evaluated. Anchor: 90+ = nothing material; 75 = solid with fixes; 60 = needs work; 40 = significant problems; <25 = broken.
- Areas scored `null` are excluded and the weights renormalised; the result is labelled **partial** with the missing areas. (`pxdlib/score.py`)
- Native upstream scores are kept separately: ui-ux-audit style `/100` (deductions per confirmed finding) and design-review `0-4` bands. They are never averaged into the PXD score.

## Release gate
`blocked` if any open finding has `TASK_FAILED`, `FALSE_SUCCESS`, `BROKEN`, `FUNCTIONAL_REGRESSION`, `DATA_LOSS`, severity blocker, or a critical `ACCESSIBILITY_FAILURE` — whatever the score.
`conditional` if areas are missing or open criticals remain. `insufficient-evidence` if nothing was scored. `pass` otherwise.

## Priority (backlog order)
`priority = severity(5..1) x evidence(verified 1.0, observed 0.8, hypothesis 0.5, unverified 0.3) x reach(0.5 + k/n) x journey(1.3 for onboarding/activation) / sqrt(effort S1 M2 L3 XL5)`.
A planner may reorder with a written reason (dependency, legal deadline, cheap bundle).

## Never
- Report synthetic success rates as real conversion or churn.
- Average scores with different scales.
- Call a partial score complete.
