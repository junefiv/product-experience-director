# audit — combined product experience audit (V1)

No source changes. Output: `reports/ux-research-report.md`, `reports/ui-audit-report.md`, `findings.json`, `evaluation.json`, `improvement-backlog.md`, `reports/executive-summary.md`.

| Step | Who | Quick | Standard | Deep |
|---|---|---|---|---|
| 1 Context | director | read README / landing / store copy, list core tasks | + product-strategist brief | + full `discover` |
| 2 Personas & scenarios | persona-researcher | 3 personas, 2-3 tasks | 4-5, 3-5 tasks | 6+, all core tasks |
| 3 Baseline capture | ui-quality-auditor | key screens measured | + dark mode / font scale | + all states |
| 4 Blind runs (parallel) | synthetic-user | 1 run per persona x task | 3 runs on core tasks | 3 runs on all |
| 5 Expert review (parallel with 4) | product-designer (review), ux-planner (walkthrough) | designer only | both | both + design-strategist |
| 6 CX | cx-growth-analyst | skip (list as not verified) | yes | yes + calibration if data |
| 7 Verify, flag, merge | evidence-qa-analyst | yes | yes | yes |
| 8 Score, gate, backlog, report | director | yes | yes | yes |

Rules
- Steps 4 and 5 start together and do not see each other's output.
- Briefs for step 4 come from `templates/tester-brief.md` only.
- Quick depth evaluates `ux`, `ui`, `accessibility`; `product_value`, `cx`, `resilience` stay `null` unless evidence exists. Say the score is partial.
- Report from `templates/report-audit.md`. Each top finding gets a card (`templates/finding-card.md`).
