# ux — usability and information architecture (V1)

1. Personas and scenarios (reuse or create; 2-5 core tasks).
2. Blind synthetic runs, as in `simulate`.
3. **ux-planner** cognitive walkthrough of the same tasks from screenshots and code (independent of step 2).
4. **ux-planner** IA check: navigation depth, labels against the persona's vocabulary, findability of the top 5 tasks, consistency of patterns (back, close, save, undo).
5. **evidence-qa-analyst**: verify, flags, merge. Walkthrough findings confirmed by a synthetic run become `observed`; the rest stay `hypothesis`.
6. **evaluation**: `ux` (+ `resilience` if error-recovery was tested).

Report: the UX sections of `templates/report-audit.md`.
