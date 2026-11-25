# V3 regression check (measurement-only)

Three fixes from the audit backlog were applied to a scratch copy of the demo (`fix.diff`): `.muted` contrast, a 48 px overflow button with an accessible name, and save validation before the toast. The copy was re-measured with uicheck plus a `render.py` capture of the empty-save state, as run `20261125-0930-regression` with `--baseline 20261125-0921-audit`.

`pxd.py compare-versions <baseline> <candidate> --retested PXD-003` → `version-comparison.json`:

- **fixed**: contrast (re-measured by the same uicheck files) and the false "Saved ✓". The second was re-checked by hand on `after-app-form-save-empty.png`, which now shows "Add a name and a time like 21:30".
- **persisting**: the 37x17 px "Log in" link, the 40 px-tall sign-up inputs, the widow and the padding candidates.
- **not re-tested**, so **not** counted as fixed: hidden add action (needs synthetic re-runs), landing copy, sign-up errors, and Insights overflow. Insights overflow was not fixed and its state was not re-captured.
- verdict **mixed**.

The first version of `regress` reported all ten absent findings as "fixed", including ones that were never re-tested and one that was not fixed at all. That bug was fixed here. Absent findings are now judged only when the candidate run re-produced their evidence (`scripts/pxdlib/regression.py`; test `test_absent_but_not_retested_is_not_fixed`).

No synthetic users were re-run for this check, so task success before/after is not compared.
