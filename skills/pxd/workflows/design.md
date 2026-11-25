# design — rendered prototypes and design validation (V2)

Input: a plan (`product-requirements.md`) or a finding list; otherwise run `plan` first.

1. **design-strategist**: `design-system.md` (tokens from the real product + UI/UX Pro Max direction + preserve list).
2. **product-designer**: for each topic, an as-is rebuild plus A minimal fix / B UX optimisation / C redesign as working HTML prototypes in `prototypes/<topic>/`, at phone size for mobile products, with real copy and tokens. Capture with `runners/web/render.py` (and `--clicks` for flows). **No screenshots means not done.**
3. Validation (parallel and independent):
   - **synthetic-user**: same personas and goals, fresh agents, START = `file:///<abs path>/prototypes/<topic>/<alt>.html`. Include the as-is rebuild as the fair baseline.
   - **ui-quality-auditor**: uicheck on each alternative.
   - **product-designer**: comparison mode (0-4 each, shared dimensions, one winner).
4. **evidence-qa-analyst**: verify runs, merge, and `pxd.py regress <as-is run dir> <alternative run dir>` per alternative for a side-by-side (give each alternative its own run with the same measurement file names and task IDs as the as-is run, so findings are comparable).
5. Write `design-alternatives.md` and `design-spec.md` for the winner. The winner is a recommendation; implementation waits for the user (`improve`).

Prototypes are not product code: never copy them into the source tree in this mode.
