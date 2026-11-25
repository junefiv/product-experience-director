# plan — product and UX improvement plan (V2)

Input: a finished run with `findings.json` (audit, ux, cx or ui). If there is none, run a quick `audit` first and say so.

1. Director filters: verified and observed problems drive must-do work; hypotheses become research items; positive findings form the preserve list.
2. **ux-planner**: opportunity solution tree, as-is / to-be flows with step counts, feature add / merge / move / remove, user stories with Given/When/Then, screen specs with all states, effort and layer.
3. **product-strategist** (standard and deep): checks the plan against the value proposition and differentiation, and flags work that polishes a feature no job needs.
4. Priority follows `pxd.py backlog`; any change to that order needs a written reason.

Output: `product-requirements.md`, `flows.md`, `improvement-backlog.md`, findings updated to `planned`. No code changes.
