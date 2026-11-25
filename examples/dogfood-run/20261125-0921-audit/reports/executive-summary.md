# PXD audit report: http://127.0.0.1:8765/

- Run: `20261125-0921-audit` · depth quick · platform web · commit 7ea2b96
- Agents: director, persona-researcher (by director), synthetic-user x5 (emulated: general-purpose subagents, Sonnet), ui-quality-auditor (by director), product-designer review (by director), evidence-qa-analyst (by director)
- Release gate: **blocked** (PXD-001 The only way to add a habit is an unlabelled 22 px '⋯' button (critical); PXD-002 Grey helper text fails contrast (1.77-1.9:1) on every page (critical); PXD-003 'Saved ✓' toast appears even when nothing is saved (FALSE_SUCCESS); PXD-004 Landing page never says it is a habit tracker (TASK_FAILED); to verify: PXD-005 WCAG 2.2 SC 2.5.8 (target size minimum): 1 candidate(s) (targets) (critical))
- PXD score: 38.2 (partial, missing: product_value, cx, resilience)
- Evidence: observed 2, unverified 4, verified 5

> Synthetic-user results are hypotheses about real users, not measured customer behaviour.

## Critical (5)
- **PXD-001** The only way to add a habit is an unlabelled 22 px '⋯' button — `HESITATION, UNCLEAR_LABEL, WRONG_TURN, ACCESSIBILITY_FAILURE, DISCOVERABILITY` · verified · app.html header #more
- **PXD-002** Grey helper text fails contrast (1.77-1.9:1) on every page — `ACCESSIBILITY_FAILURE` · verified · .muted (index, signup, app)
- **PXD-003** 'Saved ✓' toast appears even when nothing is saved — `FALSE_SUCCESS` · verified · app.html New entry form
- **PXD-004** Landing page never says it is a habit tracker — `HESITATION, TASK_FAILED, UNCLEAR_LABEL, WRONG_TURN, VALUE_UNCLEAR, AI_SLOP, ONBOARDING_FRICTION, TRUST_DEFICIT, DELAYED_VALUE` · observed · index.html hero
- **PXD-005** WCAG 2.2 SC 2.5.8 (target size minimum): 1 candidate(s) (targets) — `ACCESSIBILITY_FAILURE` · unverified · http://127.0.0.1:8765/index.html

## Major (3)
- **PXD-006** Sign-up errors are bare codes (ERR_400, ERR_422 validation_failed) — `UNHELPFUL_ERROR` · verified · signup.html
- **PXD-007** Insights table overflows the screen by 91 px at 360 px width — `RESPONSIVE_BREAK` · verified · app.html Insights
- **PXD-008** WCAG 2.2 SC 2.5.8 (target size minimum): 9 candidate(s) (targets) — `ACCESSIBILITY_FAILURE` · unverified · http://127.0.0.1:8765/signup.html

## Polish (2)
- **PXD-009** Single-word last lines: 1 candidate(s) (widows) — `TYPOGRAPHY_ISSUE` · unverified · http://127.0.0.1:8765/index.html
- **PXD-010** Asymmetric padding: 1 candidate(s) (pad_asymmetry) — `SPACING_INCONSISTENCY` · unverified · http://127.0.0.1:8765/index.html

## Keep (positive findings, 1)
- PXD-011 Checking a habit off is one large tap with clear feedback

## Not verified in this run
- Plugin agents and plugin MCP tools were not loaded in this session: synthetic users were general-purpose subagents told to use only the built-in browser. Blind isolation was prompt-level here, not enforced by tool frontmatter.
- Returning-user success (2 runs) could not be verified: testers closed their tabs and the built-in browser saves no screenshot files.
- first-look (first-impression) task was planned but not run; replaced by in-app return-user runs to reach the add-habit defects.
- Expert findings (product-designer review, UI confirmations) were written by the director, who had seen the seeded-defect key: not independent.
- Quick depth: 1 run per persona and task; product_value, cx, resilience not scored; no dark mode or 768/1280 state captures for app states.
