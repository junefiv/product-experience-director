# Third-party notices

PXD builds on the methods of seven open-source projects. Exact commits are pinned in
`upstream-lock.json`. Full license texts are in `licenses/`.

| Project | Author | License | How PXD uses it |
|---|---|---|---|
| [user-simulation](https://github.com/PabloManzoni/user-simulation) | Pablo Manzoni | MIT | Method: per-screen persona reactions, Nielsen 10 heuristics, one-page action summary. Rewritten in `agents/synthetic-user.md`, `agents/persona-researcher.md`, `skills/pxd/frameworks/heuristics.md`. |
| [ux-stranger](https://github.com/BigDaveP/ux-stranger) | David Pigeon | MIT | Method + adapted rules: blind tester with no code access, goal-only briefs, run JSON, per-run flag rules and ≥2-of-3 aggregation (`scripts/pxdlib/flags.py`). |
| [tardigrade](https://github.com/noemit/tardigrade) | noemit | MIT | Method: rubric-driven exploration, evidence-backed finding cards with screenshots and logs. The Node app is not bundled. |
| [ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | NextLevelBuilder | MIT | **Vendored** in `vendor/ui-ux-pro-max/` (design data CSVs and search / design-system scripts), unmodified. |
| [design-review](https://github.com/humbleteam/design-review) | Humbleteam | MIT | Method: 0–4 score bands, max-6 ranked issues, Before / After / Why with citations, A-vs-B comparison. Rewritten in `agents/product-designer.md`. |
| [ui-ux-audit-skill](https://github.com/EnchStyle/ui-ux-audit-skill) | EnchStyle | MIT | **Vendored** `vendor/ui-ux-audit/uicheck.py` (Playwright render measurement at 360/768/1280), unmodified; 16-category sweep and severity method rewritten in `agents/ui-quality-auditor.md`. |
| [autonboard](https://github.com/productlayers/autonboard) | productlayers | **No license** | Not copied. The general ideas (HVA hypothesis vs observed path, time-to-value) are common product-analytics concepts, reimplemented independently in PXD's own words in `skills/pxd/frameworks/journey-hva.md`. No code or prompt text from this repository is included. |

Each MIT license requires the copyright notice and permission notice to be included with
copies or substantial portions; those are reproduced verbatim in `licenses/<project>.LICENSE`.
