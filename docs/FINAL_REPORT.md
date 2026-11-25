# PXD build report: V1-V3 (2026-11-25)

Repository: `C:\product-experience-director` (local git, branch `main`, not pushed, no GitHub repository created).

## Verified

| Check | Result |
|---|---|
| Unit and structure tests (`python -m unittest discover -s tests`) | **46 pass**: schemas, flag rules, merge, score and gate, regression, memory, calibration, adapters, CLI, Android audit (offline fixture), adb MCP protocol surface, manifests, agent frontmatter, Blind Context Isolation tool lists, workflow and reference integrity, licenses, committed dogfood run validity |
| Official validator `claude plugin validate .` (Claude Code CLI via npm) | **Validation passed, nothing to report**: 1 skill (`pxd:pxd`), 10 agents, 2 MCP servers |
| `claude plugin marketplace add C:\product-experience-director` + `plugin install pxd@product-experience-director` | **Succeeded**, enabled. Run in an isolated config dir so your own Claude settings were not changed |
| adb MCP server | Answers initialize / tools/list / tools/call (`devices`) over stdio; exposes only 11 screen tools |
| Vendored UI/UX Pro Max search | Runs (`search.py … --domain style`) |
| Vendored uicheck | Runs on 3 pages × 3 widths through the UTF-8 wrapper |
| `render.py` | Captures pages, click-through states and overflow per step |
| Dogfood quick audit (web, seeded demo) | Completed end to end; release gate **blocked**, partial score 38.2; 6 of 8 seeded defects found by blind or measured means; see `docs/DOGFOOD.md` |
| V3 regression on real fixes | `compare-versions` → **mixed**: 2 fixed (re-measured / re-checked), 4 persisting, 4 not re-tested; see `examples/dogfood-run/v3-regression/` |

## Implemented, not exercised end to end

- **Running `/pxd` inside Claude Code with the plugin loaded.** This build session could not load plugin agents or MCP servers. In the dogfood, synthetic users were general-purpose subagents limited by instruction to the built-in browser, not by the `tools:` frontmatter. Untested so far: `pxd:synthetic-user` really cannot call Read/Bash, the `mcp__plugin_pxd_browser__*` / `mcp__plugin_pxd_android__*` tool names resolve as written, and bare `/pxd` works without `/pxd:pxd`. **First thing to try after install:** `/pxd audit http://127.0.0.1:8765/ --depth quick` against `examples/seeded-demo`.
- **Android path on a device.** No device was connected. The adb MCP server, `android_audit.py` (offline fixture only) and the Android adapter are tested without a device. `alt-any-skip` was not touched.
- **V2 modes `discover`, `benchmark`, `cx`, `plan`, `design`, `compare`.** Agents, workflows and templates exist, and `render.py` (prototype capture) works, but no A/B/C prototype set was produced or re-tested with synthetic users.
- **V3 `improve` loop with the implementation-agent on a branch.** It was not run: the regression check used fixes applied by hand to a scratch copy. `full` was not run. The memory CLI was used in the dogfood. `calibrate` is covered only by unit tests: no real GA4, PostHog or Clarity export was used.
- **Playwright MCP `--output-dir`.** How screenshot paths resolve relative to the project was not observed.

## Known limitations

- `adb input text` cannot type Korean or emoji. The Android tester reports this as a test limitation.
- Synthetic users are hypotheses. Quick depth is 1 run per persona and task, so a "3/3" there means three personas, not repeated trials.
- `plugin validate` notes that `network.hosts` is not declared. That only matters for directory submission.
- `vendor/ui-ux-pro-max` adds about 3.5 MB to the plugin.

## Commits (local only)

See `git log` in the repository. Nothing has been pushed. The GitHub repository has not been created.
