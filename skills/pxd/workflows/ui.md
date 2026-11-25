# ui — measured UI, 16-category sweep, design review (V1)

1. **ui-quality-auditor**: measure every key screen (web: uicheck at 360/768/1280, plus dark if supported; Android: `android_audit.py` per screen with screenshots), adapt to candidates, confirm each on the screenshots, sweep the 16 categories, native /100 score.
2. **product-designer** (review mode, independent of step 1): one 0-4 band per screen, at most 6 Before/After/Why issues each, what to keep.
3. **design-strategist** (standard and deep): token census and drift, direction from UI/UX Pro Max, anti-patterns.
4. **evidence-qa-analyst**: merge (UI and design-review findings about the same element merge), `verify-evidence --write`, validate.
5. **evaluation**: `ui`, `accessibility` (+ `resilience` if states were checked). Native scores sit beside the PXD score and are not averaged into it.

Report: `templates/report-ui.md`.
