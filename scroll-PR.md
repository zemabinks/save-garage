## What this changes

Open **Garage → Car Editor Studio**, start loading a model and scroll the vehicle list before it finishes. In 1.62.0, refreshing the model can replace the whole car strip and jump back to the first vehicle. Keyboard focus can move as well.

This keeps the existing strip, updates its contents and restores both scroll axes through a Studio refresh. Car buttons are identified by their vehicle so focus can return to the same entry. Model loading and save data are untouched.

**Quick check** · Start at the first car, then move focus down the list while the model is loading. Let the model finish, then repeat with a failed load. Try a narrow window with a horizontal car list too.

## How it was tested

In Chrome, after a controlled model completion the original list moved from 805 px to 0 and focus went from Comet 20 to Comet 01. With the patch the offset stayed at 805 px and focus stayed on Comet 20. In a separate Mac WebKit check the original lost 724 px vertically and 415 px horizontally. The patch retained each position. The 3D loader was simulated to make completion deterministic.

### Full test suite

- Command · `python3 -m pytest tests -q`
- Result · `6862 passed, 637 skipped, 3 warnings, 60076 subtests passed in 1101.93s (0:18:21)`
- New test · `tests/test_studio_list_refresh.py` — The regression exercises the actual refresh function and checks the strip, both scroll axes and the subsequent mount. The original replaces the strip.
- [Before and after test run](https://github.com/zemabinks/save-garage/actions/runs/49435702047) · [One-commit diff](https://github.com/zemabinks/save-garage/commit/b27ca67a0c3e7f410c81ec509f8f3197a3171ea6)

The [initial run](https://github.com/zemabinks/save-garage/actions/runs/49432299228) exposed unrelated test setup requirements. The clean rerun uses Python 3.12 and Pillow 11.3.0, a local Git checkout of main for the Wardrobe report and the 36 + 9 translation keys from upstream commits 4e70ded1 and 5ee52ae8. [Runner setup](https://github.com/zemabinks/save-garage/blob/6ed06808114e29ee401e938e24b37889329e99ad/.github/workflows/verify-vehicle-1620.yml) supplies those inputs outside the contribution, with no test edits or exclusions.

### `node --check`

`node --check ui/app.js` passed. This is the only changed JavaScript file.

### On a console

- [x] This does not change what is written to a save.
- [ ] Tested on a console.

**Not tested on a console.** This is a UI change.

### Screenshots

Synthetic vehicles in the 1.62.0 UI. Same inputs on both sides. [All three comparisons](https://github.com/zemabinks/save-garage/tree/5206fae3471994c740064cbfc0f7077c8d3ab62a).

| While loading | Before · Focus jumps to 01 | After · Focus stays on 20 |
|---|---|---|
| ![While loading](https://raw.githubusercontent.com/zemabinks/save-garage/5206fae3471994c740064cbfc0f7077c8d3ab62a/scroll-start.png) | ![Before · Focus jumps to 01](https://raw.githubusercontent.com/zemabinks/save-garage/5206fae3471994c740064cbfc0f7077c8d3ab62a/before-loaded.png) | ![After · Focus stays on 20](https://raw.githubusercontent.com/zemabinks/save-garage/5206fae3471994c740064cbfc0f7077c8d3ab62a/scroll-loaded.png) |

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
