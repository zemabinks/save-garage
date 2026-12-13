# PS5 Pro bulk-plate verification

Status: **Not tested on a console.** No console success or human review is claimed.

Use a separately approved development build that contains the unified plate editor. Record its exact commit and build number before testing.

Record your PS5 Pro system software, GTA VI game version and edition, save slot, date and enhanced commit privately. Never publish account identifiers or a save file.

## Preparation

1. Use a disposable story-mode test save with several eligible parked vehicles in at least two garages. Use different starting plates. Do not use the only copy of your main progress.
2. Follow the [official transfer guide](https://savegarage.dev/guide). Keep the original download, Save Garage’s known-working backups and a separate protected copy. Verify that the backup is present and that the official recovery path is available before any transfer step that removes a console copy. If recovery is uncertain, stop before transferring.
3. Capture each test vehicle’s plate, garage, parking space, ownership, colors, livery, upgrades and condition. Record money and story/mission progress for comparison. Hide account names in any shared image.

## App and console checks

1. Launch the personal version and confirm its modified-build label and the recorded version. Open only the backed-up test save.
2. In Garage → Your garages, open **Change plates on many cars**. With Experimental off, paste `ab123` and confirm **AB ◉ 123** across the compatible gallery. Try `A1` and `2F 2F`. For separate trials, include the one-row examples `PARTYGR` and `PARTYGRL`. Keep a separate record of the seven-character result. Return to split mode, enter `ZE` and `MAN`, and confirm **All garages**.
3. Check eligible, already-matching and skipped counts against the actual cars. Note placeholder/street-form warnings; test ordinary records first. Read-only and missing records must stay unchanged.
4. Apply. Verify that individual plate edits appear in the existing pending bar and vehicle cards, and that nothing transfers or saves automatically.
5. Before saving, try Undo. Confirm that previous plate edits return and unrelated pending edits remain. Apply again, customize one car individually, and undo the bulk action; the individual choice must survive. Also try one garage as the scope and two successive bulk actions.
6. Finish with the desired `ZE` / `MAN` selection. Use the existing **Save edits** workflow. Undo history for this bulk operation ends when its edits are saved.
7. Transfer only the test save back using the official workflow, after checking backups again. Do not improvise deletion or recovery steps.
8. Load GTA VI. Visit each affected garage and inspect at least one vehicle from each. Confirm the requested plate and the emblem separation. Check that skipped cars remain unchanged.
9. Save in a separate test slot if the game permits, reload, and confirm the plates persist. Placeholder/street-form records may revert; record that separately rather than treating it as success.
10. Compare ownership, garage/spot, paint, livery, upgrades, condition, money and progression with the preparation evidence. Report any difference, load error, missing car, unexpected warning or crash.

Repeat with one garage and one unchecked vehicle. In a separate backed-up trial, use **Clear text**, enable Experimental and choose a design or frame. Confirm the original text survives a game reload. Note any differences between the plate shown on the car and the gallery preview.

Capture app counts, the preview, pending edits, and in-game before/after/reload evidence. Do not share the save itself. If anything unexpected occurs, stop testing, preserve the original and modified copies, and use the official recovery path to restore the known-working backup. Do not overwrite that backup with a failed test.

Report which records and scopes passed, which were skipped, and which remain untested. Only then can actual console evidence be added to a future PR.


## Studio fitment on PS5 Pro

Use the backed-up test slot above. Record the game build, fork version, vehicle, original wheels and the exact option label. Change one value per run so you can identify which change persisted.

| Test | Compare in Studio, after transfer, and after restarting the game |
| --- | --- |
| Front rim offset | Photograph both axles at stock, then change only the front and check the rear stays at stock. |
| Rear rim offset | Repeat with only the rear changed. Record clipping at steering lock. |
| Camber | Compare the wheel angle on level ground with the same camera position. |
| Borrowed fitment | Note the donor model and compare the result with a native fitment option on the same car. |

Record each setting as persisted, reverted, visually different, or untested. Keep the unmodified slot available for recovery.
