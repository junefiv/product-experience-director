# Journey, high-value action and time to value

PXD's own formulation. (Concepts like activation events and time to value are standard product analytics vocabulary; no text or code from any unlicensed project is used.)

## Nine stages
| Stage | Question for the persona |
|---|---|
| acquisition | Would I even look at this? (store listing / landing promise) |
| comprehension | Do I understand what it is and why it is for me? |
| consideration | Is it better than what I do now? |
| onboarding | Is setup acceptable for what I expect to get? |
| activation | Did I get the core value once? |
| engagement | Can I use it comfortably for its main purpose? |
| retention | Do I have a reason to come back tomorrow? |
| revenue | Is it worth paying for (or watching ads for)? |
| advocacy | Would I recommend it, and to whom? |

Per stage and persona record: intended action (team), actual action (observed), expected value, experienced value, friction, emotion, drop-off reason, improvement. Stages a single session cannot show (acquisition traffic, multi-day retention, real revenue) are written as **hypothesis** or **not observed**.

## High-value action (HVA)
1. **Team hypothesis** — the action the team believes predicts staying (from their words, events, onboarding goals). Written before looking at runs.
2. **Independent inference** — what a newcomer, reading only the product, would consider the point of it.
3. **Observed path** — what synthetic users actually did on the way, and whether they reached the HVA.
Gaps: team HVA ≠ inferred HVA → `VALUE_UNCLEAR`; HVA reached only after many demands → `DELAYED_VALUE` / `ONBOARDING_FRICTION`; reached but `would_return = false` → `RETENTION_RISK`.

## Time and steps to value
Count from cold start: screens, actions, account / permission / payment demands, seconds (from tool timestamps), until the first moment the persona says they got something of value. Report the median across personas and the worst persona. Compare with competitors when benchmarked.

## Value gap
Put the product's promise (its own words) next to each persona's `value_understood`. A mismatch is the most important CX finding, even if every task succeeded.
