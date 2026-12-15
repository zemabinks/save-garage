## What this changes

A vehicle can have its own saved parts record without occupying a garage spot. In 1.62.0 the Share list rejects it as unparked. This lets **Garage → Share** export the saved configuration of an eligible personal or phone-list vehicle, including a tracked personal vehicle. The change is experimental.

The source is read only. The record must be unique, valid and match the vehicle. Missing, mismatched, restricted and ambiguous records still fail. The code leaves out identity, live state, tracking and cargo. Existing parking rules for regular export, active garage cars and the destination’s import checks stay in place. Storage exports have a null spot and the response reports `tested: false`.

**Quick check** · Compare a parked vehicle, a personal one, a phone-list vehicle and a vehicle without a parts record. Check that the first three can be shared and the last still explains why it cannot. Preview the exported code and the multi-car file in a second test save. No parking or edits are required on the original.

## How it was tested

The API tests use two synthetic saves. They check the original bytes before and after the operation, compare a parked car’s code, round-trip personal and phone-list builds through code and file import, and exercise refusal cases including bad checksums and shared records. The screenshots use simulated Garage rows. The engine is tested separately. No claim of in-game compatibility is made.

### Full test suite

- Command · `python3 -m pytest tests -q`
- Result · `6864 passed, 637 skipped, 3 warnings, 60081 subtests passed in 1099.55s (0:18:19)`
- New test · `tests/test_vehicle_share_storage.py` — The regression covers mixed exports, re-import and refusal paths. The original reports both valid stored vehicles as unavailable.
- [Before and after test run](https://github.com/zemabinks/save-garage/actions/runs/49435702047) · [One-commit diff](https://github.com/zemabinks/save-garage/commit/dea78b3541ec7f6e51692525e90375f8712c8935)

The [initial run](https://github.com/zemabinks/save-garage/actions/runs/49432299228) exposed unrelated test setup requirements. The clean rerun uses Python 3.12 and Pillow 11.3.0, a local Git checkout of main for the Wardrobe report and the 36 + 9 translation keys from upstream commits 4e70ded1 and 5ee52ae8. [Runner setup](https://github.com/zemabinks/save-garage/blob/6ed06808114e29ee401e938e24b37889329e99ad/.github/workflows/verify-vehicle-1620.yml) supplies those inputs outside the contribution, with no test edits or exclusions.

### `node --check`

`node --check ui/app.js` passed. This is the only changed JavaScript file.

### On a console

- [x] This does not change what is written to a save.
- [ ] Tested on a console.

**Not tested on a console.** The new export path is experimental. The existing importer is unchanged.

### Screenshots

Synthetic vehicles in the 1.62.0 UI. Same inputs on both sides. [All three comparisons](https://github.com/zemabinks/save-garage/tree/5206fae3471994c740064cbfc0f7077c8d3ab62a).

**Before · Only the parked car has Share**

![Before · Only the parked car has Share](https://raw.githubusercontent.com/zemabinks/save-garage/5206fae3471994c740064cbfc0f7077c8d3ab62a/before-storage.png)

**After · Two eligible builds are available and the car without a record is still blocked**

![After · Two eligible builds are available and the car without a record is still blocked](https://raw.githubusercontent.com/zemabinks/save-garage/5206fae3471994c740064cbfc0f7077c8d3ab62a/storage-storage.png)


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
