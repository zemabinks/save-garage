## What this changes

In **Garage → Share → Copy code**, a browser can reject the copy even though Save Garage generated a valid code. I reproduced this with the 1.62.0 UI in a Mac WebKit test. If the clipboard accepts a delayed call, the old and new handlers both work. With a click-only clipboard the old handler tries too late.

This starts the write during the click and gives the browser a promise for the plain-text code. Only the latest valid response should win. Browsers without that API still try a text write. If permission is denied, the code opens selected in a small dialog. The import field keeps its contents. No engine, share format or import change.

**Quick check** · With a parked car, choose Share → Copy code. Try it once with clipboard access allowed and once with it blocked. In the second case, copy the selected text manually or use the dialog’s Copy code button. Close the dialog and check that any draft in Import is intact.

## How it was tested

I delayed an 82-character SGV2 response by 360 ms in WebKit. With a simulated clipboard requiring the write during the click, the original call saw inactive user activation. The patch started while activation was still present and supplied the exact code. I also checked the selected fallback, an existing import draft and a narrow dialog in Chrome. The tests used simulated clipboard policies and never touched the system clipboard.

### Full test suite

- Command · `python3 -m pytest tests -q`
- Result · `6862 passed, 637 skipped, 3 warnings, 60076 subtests passed in 1387.33s (0:23:07)`
- New test · `tests/test_copy_vehicle_click.py` — The regression exercises the real click handler, reverses two response times and checks a refused response. The original handler waits for the response before beginning a clipboard write.
- [Before and after test run](https://github.com/zemabinks/save-garage/actions/runs/49435702047) · [One-commit diff](https://github.com/zemabinks/save-garage/commit/5ed9a74319cac0840067e4c07374769acd8c87ea)

The [initial run](https://github.com/zemabinks/save-garage/actions/runs/49432299228) exposed unrelated test setup requirements. The clean rerun uses Python 3.12 and Pillow 11.3.0, a local Git checkout of main for the Wardrobe report and the 36 + 9 translation keys from upstream commits 4e70ded1 and 5ee52ae8. [Runner setup](https://github.com/zemabinks/save-garage/blob/6ed06808114e29ee401e938e24b37889329e99ad/.github/workflows/verify-vehicle-1620.yml) supplies those inputs outside the contribution, with no test edits or exclusions.

### `node --check`

`node --check ui/app.js` passed. This is the only changed JavaScript file.

### On a console

- [x] This does not change what is written to a save.
- [ ] Tested on a console.

**Not tested on a console.** This is a UI change.

### Screenshots

Synthetic vehicles in the 1.62.0 UI. Same inputs on both sides. [All three comparisons](https://github.com/zemabinks/save-garage/tree/5206fae3471994c740064cbfc0f7077c8d3ab62a).

**Before · Copy fails with a click-only clipboard**

![Before · Copy fails with a click-only clipboard](https://raw.githubusercontent.com/zemabinks/save-garage/5206fae3471994c740064cbfc0f7077c8d3ab62a/before-copy.png)

**After · The same code copies**

![After · The same code copies](https://raw.githubusercontent.com/zemabinks/save-garage/5206fae3471994c740064cbfc0f7077c8d3ab62a/copy-copy.png)

**Blocked clipboard · A selectable code stays available**

![Blocked clipboard · A selectable code stays available](https://raw.githubusercontent.com/zemabinks/save-garage/5206fae3471994c740064cbfc0f7077c8d3ab62a/copy-blocked.png)


## AI use

- [ ] None
- [ ] Some
- [ ] Most
- [x] All

OpenAI Codex (GPT-6) wrote the changes, regression tests and this description, and ran the automated checks. The reported problem and requested behavior came from the user.

- [ ] A human read, understood and tested every line of this pull request.

## Checklist

- [ ] I read [CONTRIBUTING.md](https://github.com/NotHGM/save-garage/blob/main/CONTRIBUTING.md). This is one topic and larger changes were discussed first.
- [x] No unrelated changes.
- [x] The full test suite was run and everything passes. The result is above.
- [x] `node --check` was run on every UI file I changed.
- [x] No evidence notes or expected test results were changed to make this pass.
- [x] No prebuilt binaries.
- [x] Nothing asks users to run scripts or commands.
- [x] Story mode only.
- [x] No personal saves, backups, account names or IDs.
- [x] New page text is available in English.
- [ ] I agree that my contribution is released under the GNU GPL v3 with the additional terms in `NOTICE`.
