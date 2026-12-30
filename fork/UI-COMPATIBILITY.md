# Integrating HGM changes in both interfaces

New profiles start in **zema design**. The first idle console setup screen introduces the picture menu beside **Preview the editor**. A profile that used the original layout before this change keeps it and gets one invitation. A saved choice skips the introduction. **Colours** switches layouts in either direction.

Check first use on clean and returning profiles. Run the paired comparison with both layouts selected explicitly. Keep one set of save handlers, safety checks, keyboard commands and working controls. Changing design must never recreate the editor, apply a draft, start a transfer or save a file.

## What runs automatically

The [section list test](desktop/gui/ui-rails.cjs) traverses the actual desktop rows with the keyboard and repeats the loop at phone width using the compact selector. The [reviewed row list](desktop/gui/paired-rails.json) identifies the expected original panel or action for each row in the example save. Changing a highlight alone fails this check. Verify the destination as well as the row order when adding a section. Keep editable fields, safety warnings and refusals reachable in the normal layout.

When collecting evidence, the test also stages the tracked build with its packaging changes and reruns the paired browser checks in a fresh disposable profile. The reports must agree before it records the staged commit. The resulting evidence covers the staged UI and engine. Native launcher behavior, signing and platform-specific checks remain separate.

The existing **Upstream compatibility** job installs the locked browser driver and requires Chrome. Its detached merge runs the fork tests and [the UI comparison](../tools/ui_compatibility.py) before the ordinary upstream tests, JavaScript checks and atomic update of develop and the recovery branch. A failed gate leaves both enhanced references unchanged. The clean main mirror may already have advanced, including on an earlier failed attempt.

The incoming merge cannot replace the gate, its test driver or the review record. It must use the versions already reviewed on develop. The Linux compatibility job in **Development downloads** repeats the paired test and verifies the reviewed sources from full Git history before the packaging jobs can run. Both paths fail on missing dependencies, missing or incomplete evidence, a stale commit or an uncommitted source change. Packaging also checks for all six tracked design assets.

The [paired control inventory](desktop/gui/paired-controls.json) records the control families and counts for the example save independently of the source hashes. A button dropped from both layouts therefore fails the inventory comparison. The browser also compares individual targets, labels, enabled states and visibility, checks the normal split selection and compact picker, clears a search with no matches, cancels the Colours dialog, and verifies a dynamically inserted, renamed, disabled and removed tab. One Escape must dismiss a success notice without also leaving the editor. These checks complement the complete editor view available through All controls.

The [review record](ui-review.json) names the last reviewed HGM main commit and the Git blob of each integrated application source. The checker compares that HGM tree with the incoming tip, the recorded fork sources with the candidate, and the original develop tree with the merged tree. This also covers a retry, an already merged tip, and a fork feature that disappears during integration. Changes to labels, translations, layout, handlers and conditional responses count even if every action name survives. Documentation and ordinary raster art or font updates do not churn the record. New code formats inside an application directory require review.

The existing compatibility artifact contains `ui-compatibility.json`, `paired-ui.json` for a completed browser run, and the check log. The source report identifies added, changed and removed files, old and new object IDs, and added or removed control and handler tokens with counts. A rename may appear as a removal and an addition. A move, a shortcut change or a new guard can have zero token delta and still block integration.

[The paired journey](desktop/gui/ui-compatibility.cjs) uses separate temporary profiles, a loopback engine and the read-only example. It opens every mapped editor section in both interfaces, compares original controls, labels, visibility, multiplicity and enabled states in context, exercises responsive help disclosures, and checks for unexpected writes. The [design journey](desktop/gui/zema-design.cjs) also exercises Colours, menu access, gestures, keyboard operation, persistence, pending edits and switching in place. Missing dependencies, a skipped or incomplete journey, stale evidence and differing effects block the sync.

A synthetic update intercepts the example's JavaScript in the browser only. It adds **Inspect space** beside the Garage tabs. That action creates **Mark space** on a later frame, disabled until confirmed. The test removes the first control, then hides the second behind its parent, and requires both negative checks to fail. The intact controls must each work by keyboard and pointer, require confirmation and increment the same test counter exactly once at 1440 × 900 and 520 × 420. The test never writes to a save.

Teleport loads its map after the section first appears. Wait for the loaded tree before recording controls. Compare each filter, its target and enabled state across the two layouts. In a separate keyboard check, open each reviewed group from its native button and from the corresponding wide Zema shortcut. Check the focus destination, search toggle and unchanged filter selection. A missing group in either report blocks packaging.

The two layouts also open **Map builder** from the example save, place one object, undo it and return focus to the same button. The example uses its own empty object list and the normal season and news readers. The character checks hold back the portrait list while the search or an open warning has keyboard focus. They include the failed download and **Try again** in the control comparison, then provide a local test portrait and check that the original card stays in place. No online account or live save is used.

## Integration checklist

Before preparing or signing any new package, download both compatibility reports for the exact release commit. Keep them together in the package directory’s `paired-editor` subdirectory or pass the directory with `--compatibility` to the [owner signing tool](desktop/UPDATES.md). It checks both reports against the local Git history again before asking for a signature. A report for a different build, an incomplete journey or a stale review stops preparation. Verification of existing signed updates is unchanged.

The regular download checks and the manual Mac fallback both require the paired journey before packaging. Each fetches official HGM main independently. For a local review, verify `upstream` points to `https://github.com/NotHGM/save-garage.git` and that its remote-tracking main is current. The proposed pin must equal the unique merge base of the integrated commit and that official history. A fork ancestor, a stale earlier base, missing history or two possible bases block the check.

The evidence validator checks the exact number of reviewed controls in each section and the help checks for each design. The browser also verifies live plate validation, the parked badge and Reset. A small test-only triangle in memory exercises the installed-model path through Garage and Studio, including replacement at the same path, reduced motion and resource disposal. For renderer changes, compare real permitted models privately as well. Keep model assets out of the fork.

1. Start with the verified fork and upstream histories in an isolated candidate. Inspect the compatibility artifact. Review **all** changed application files in both histories, including partial merges, fork-only tools, labels, dynamic controls, native menus, state dependencies and changed or removed behavior. Use the old and new blob IDs for direct diffs. The token index is a navigation aid.
2. Keep the upstream node and its handler. Prefer the actual editor section, existing tab strip or the nearest relevant row. A new named section temporarily appears under Extras. Additional utilities in the original Garage and Closet strips remain there, including ones inserted later. This save and All controls expose the original selection and complete section in Zema. Verify that every new action has a natural in-context route, then give it its intended styling. Never require switching designs.
3. Reproduce the new condition before fixing it. Exercise visible, hidden, disabled, successful, denied and cancelled paths, including keyboard, dialog focus, narrow windows, long translations, warnings and staged edits. Check equivalent effects and absence of unexpected requests. Update the routes in `ui-compatibility.cjs` and add a conditional journey for behavior the example cannot show. Preserve the controls and safeguards in Default. Add a regression for each real gap.
4. Run the tests on the integrated candidate. Inspect the real pages in both designs. Confirm native and package behavior where applicable. If directions change, trace renamed, moved and deleted controls back to both old implementations. Resolve every missing action before refreshing the review record.
5. On the verified branch, stage only reviewed changes. Generate a proposed record in a separate temporary file. Compare it with the current one and include the reviewed record with the fixes and regression tests. Run the checks again on that committed candidate. The normal workflow remains responsible for advancing protected branches. Never invoke the synchronization entry point locally.

With the fork's Python requirements, pytest, Chrome and the locked Playwright Core installed, the local commands are

```sh
# Use the project's isolated test wrapper where required.
python -m pytest -q fork/tests/test_ui_compatibility.py fork/tests/test_zema_design.py
python tools/ui_compatibility.py --upstream "$HGM_SHA" --previous "$FORK_BASE_SHA"
# Only after review and testing of the staged source, with HGM_SHA an ancestor.
python tools/ui_compatibility.py --upstream "$HGM_SHA" --propose > "$REVIEW_TMP"
```

Use verified full commit IDs. A proposal reads the index, leaves tracked files and refs unchanged, and cannot mark an update compatible on its own. For a changed example, set `FORK_UI_INVENTORY` to a fresh temporary filename to capture the proposed control list during the browser test. The test still compares the old inventory and fails on a difference. Reconcile each changed family, add effect checks and review the diff before changing the tracked inventory.

On a clean committed candidate use a fresh private output directory. Set `FORK_SYNC_OUTPUT` to it for the browser test, then run `python tools/ui_compatibility.py --release --output "$FORK_SYNC_OUTPUT"` to verify the build against its reviewed HGM base. Only the automatic sync supplies both `--previous` and `--output` for the incoming merge. It uses pre-merge develop as the source of the trusted gate and approvals.

The example cannot cover every device, model pack, save state or conditional branch. Static changes to the engine, native shell, shipped vendor code or UI therefore require review even when the example behaves identically. A maintainer must supply appropriate synthetic conditions and add interaction tests for new behavior before integration. Keep checks for privacy, disabled actions, keyboard and focus, translated copy, destructive confirmations and exact intended effects with each new journey.

## Limits

Static comparisons deliberately require a maintainer decision for changes to application code even when a control name has not changed. The built-in example cannot generate every region, device state, model pack, account condition or console response. It measures the controls in the sampled states and exercises specific effects. It cannot certify arbitrary new behavior, translations, physical-console writes or the contents of media files. Review those separately and extend the fixture and checks as needed. Expand the source scope in the checker when a new UI or behavior layer lives outside the covered directories. No new polling service, release action or permission is involved.
