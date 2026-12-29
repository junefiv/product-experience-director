# PXD status report: what is implemented and verified

First written 2026-11-25 for 3.0.0, updated 2026-12-29 for 3.0.1. Repository: <https://github.com/junefiv/product-experience-director> (public, MIT).

## Verified

| Check | Result |
|---|---|
| Unit and structure tests (`python -m unittest discover -s tests`) | **55 pass**: schemas, flag rules, merge, score and gate, regression, memory, calibration, adapters, CLI, Android audit (offline fixture), adb MCP protocol surface, manifests, agent frontmatter, Blind Context Isolation tool lists, workflow and reference integrity, licenses, committed dogfood run validity |
| Official validator `claude plugin validate .` (Claude Code CLI via npm) | **Validation passed, nothing to report**: 1 skill (`pxd:pxd`), 10 agents, 2 MCP servers |
| `claude plugin marketplace add junefiv/product-experience-director` + `plugin install pxd@product-experience-director` | **Succeeded**, enabled. Installed from the public GitHub repository without credentials, in an isolated config dir (2026-12-29) |
| adb MCP server | Answers initialize / tools/list / tools/call (`devices`) over stdio; exposes only 11 screen tools |
| `/pxd audit` on a real Android app and phone (3.0.1) | Ran on a foldable phone. It exposed four measurement and merge bugs, which are fixed and covered by 9 new tests. After the fix, screenshots are valid PNGs, and a screen that never idles is reported as **NOT MEASURED** instead of re-using an old dump |
| Vendored UI/UX Pro Max search | Runs (`search.py … --domain style`) |
| Vendored uicheck | Runs on 3 pages × 3 widths through the UTF-8 wrapper |
| `render.py` | Captures pages, click-through states and overflow per step |
| Dogfood quick audit (web, seeded demo) | Completed end to end; release gate **blocked**, partial score 38.2; 6 of 8 seeded defects found by blind or measured means; see `docs/DOGFOOD.md` |
| V3 regression on real fixes | `compare-versions` → **mixed**: 2 fixed (re-measured / re-checked), 4 persisting, 4 not re-tested; see `examples/dogfood-run/v3-regression/` |

## Implemented, not fully verified

- **Web audit with the installed plugin's own agents.** The recorded web dogfood was made before the plugin could be loaded, so its synthetic users were general-purpose subagents limited by instruction, not by the `tools:` frontmatter. There is no recorded check yet that `pxd:synthetic-user` is refused when it tries Read or Bash. **Good first run after install:** serve `examples/seeded-demo` and run `/pxd audit http://127.0.0.1:8765/ --depth quick`.
- **Android on other devices.** One phone and one app were tested. Other screen sizes, Android versions and manufacturers were not.
- **V2 modes `discover`, `benchmark`, `cx`, `plan`, `design`, `compare`.** Agents, workflows and templates exist, and `render.py` (prototype capture) works, but no A/B/C prototype set was produced or re-tested with synthetic users.
- **V3 `improve` loop with the implementation-agent on a branch.** It was not run: the regression check used fixes applied by hand to a scratch copy. `full` was not run. The memory CLI was used in the dogfood. `calibrate` is covered only by unit tests: no real GA4, PostHog or Clarity export was used.
- **Playwright MCP `--output-dir`.** How screenshot paths resolve relative to the project was not observed.

## Known limitations

- `adb input text` cannot type Korean or emoji. The Android tester reports this as a test limitation.
- Synthetic users are hypotheses. Quick depth is 1 run per persona and task, so a "3/3" there means three personas, not repeated trials.
- `plugin validate` notes that `network.hosts` is not declared. That only matters for directory submission.
- `vendor/ui-ux-pro-max` adds about 3.5 MB to the plugin.
