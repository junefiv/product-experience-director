# compare — compare 2-3 designs, versions or prototypes (V2)

Inputs: two or three targets (URLs, prototype files, screenshots, or run IDs).

- **Two run IDs** → `pxd.py compare-versions <runA_dir> <runB_dir>` and a short report; no new testing unless asked.
- **Designs or prototypes** → same personas and goals on each (fresh synthetic agents, order randomised per persona), uicheck on each, product-designer comparison (0-4, shared dimensions, one winner, at most 3 fixes for it).

Rules: identical scenarios, viewport and state for every option. An option that could not be tested is not ranked.

Report: the comparison section of `design-review.md` plus a table (success, steps, ease, native scores, issues).
