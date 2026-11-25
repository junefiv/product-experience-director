# Design review bands and comparison

Method from design-review (MIT, Humbleteam); wording written for PXD.

## One band per screen (0-4)
| Band | Meaning | Fix cost |
|---|---|---|
| 0 Broken | fails basic accessibility, hierarchy or trust | rebuild |
| 1 Significant rework | flat hierarchy, generic copy, many heuristic violations | restructure |
| 2 Needs work | structure sound, craft weak (type, spacing, contrast) | redo the craft |
| 3 Solid | 1-3 polish items | discrete fixes |
| 4 Ship-ready | nothing material | none |

When two bands fit, the **cost of the fix** decides. A count is evidence, not a threshold; one task-blocking or accessibility-floor violation alone can set band 0-1.

## Issues
At most 6 per screen, ranked by impact. Each: **Before** (what is there, with screenshot ref) → **After** (concrete change) → **Why** (one cited principle). A seventh issue means the band is 1 or 0 — say so rather than trimming quietly. Always list what to keep.

## Comparison
Score each option, compare on shared dimensions (task success, steps, clarity, hierarchy, accessibility, brand fit, effort), name **one** winner and the reason, give at most 3 fixes the winner still needs.
