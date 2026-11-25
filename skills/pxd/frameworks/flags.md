# Unified flag taxonomy

Source of truth in code: `scripts/pxdlib/taxonomy.py` and `schemas/finding.schema.json`. The UX run flags and their rules come from ux-stranger (MIT); Product, CX, UI and QA flags are PXD additions.

| Category | Flag | Meaning | Default severity |
|---|---|---|---|
| Product | `VALUE_UNCLEAR` | user cannot tell what they get or why it matters | critical |
| Product | `NO_DIFFERENTIATION` | no reason to choose this over the alternative | major |
| Product | `SWITCHING_COST` | moving from the current alternative costs too much | major |
| Product | `FEATURE_GAP` | a job the target user needs has no feature | major |
| Product | `FEATURE_OVERLOAD` | features with no job crowd the product | minor |
| CX | `ONBOARDING_FRICTION` | sign-up / setup burden before value | major |
| CX | `DELAYED_VALUE` | too many steps or too long until the first value moment | major |
| CX | `TRUST_DEFICIT` | data, permission or payment request without enough reason | major |
| CX | `RETENTION_RISK` | no reason to come back | major |
| CX | `CONVERSION_BARRIER` | something blocks paying / upgrading / inviting | major |
| UX | `TASK_FAILED` | verified not completed | critical |
| UX | `FALSE_SUCCESS` | user believed it worked, verification says no | critical |
| UX | `NO_CONFIRMATION` | worked, but nothing confirmed it | major |
| UX | `BROKEN` | product reached a broken state | critical |
| UX | `DISCOVERABILITY` | stuck; looked somewhere else for it | critical |
| UX | `INEFFICIENT_PATH` | steps / optimal > 1.5 (minor), > 2.0 (major) | minor |
| UX | `BACKTRACK` | went back without progress (≥2 in a run = major) | minor |
| UX | `WRONG_TURN` | expectation not met (≥3 in a run = major) | minor |
| UX | `HESITATION` | ≥2 options weighed with confidence ≤2 (major before a wrong turn) | minor |
| UX | `UNCLEAR_LABEL` | a label/icon/term confused them | minor |
| UX | `UNHELPFUL_ERROR` | error shown, user did not know how to fix | major |
| UX | `LOW_EASE` | succeeded but rated ease ≤2/5 | minor |
| UX | `COGNITIVE_OVERLOAD` | too much to read or decide at once | major |
| UX | `MENTAL_MODEL_MISMATCH` | product behaves unlike the user's model (e.g. tap = next, not pause) | major |
| UI | `VISUAL_HIERARCHY` | the eye does not land on what matters | major |
| UI | `DESIGN_SYSTEM_DRIFT` | tokens/components inconsistent | minor |
| UI | `TYPOGRAPHY_ISSUE` | size, measure, breaking, weight problems | minor |
| UI | `SPACING_INCONSISTENCY` | alignment / spacing rhythm problems | polish |
| UI | `VISUAL_CLUTTER` | too many competing elements | minor |
| UI | `AI_SLOP` | generic AI-made look: stock gradients, emoji icons, sameness | minor |
| UI | `BRAND_MISMATCH` | looks unlike the brand or audience | minor |
| QA | `RESPONSIVE_BREAK` | layout breaks at a size / orientation / font scale | major |
| QA | `ACCESSIBILITY_FAILURE` | WCAG / platform a11y floor missed | critical |
| QA | `MISSING_STATE` | no empty / loading / error / offline state | major |
| QA | `FUNCTIONAL_REGRESSION` | something that worked before is broken after a change | blocker |
| QA | `DATA_LOSS` | user data lost or corrupted | blocker |
| — | `POSITIVE` | works well; preserve | — |

## When a flag becomes a finding (synthetic runs)
A flag is a finding if it occurs in ≥2 of 3 runs (≥40% when N≠3) or is critical and occurs once. Others are **weak signals**: listed, no fix required. Implemented in `pxdlib/flags.py`.

## Severity
blocker: cannot use / data loss / legal floor · critical: a core task is impaired or a user is misled · major: real cost to many users · minor: friction · polish: craft.
