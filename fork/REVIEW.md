# Bulk plates: guided review and AI disclosure

Human review: **pending**. Console verification: **Not tested on a console**. Upstream submission: blocked by the current PR pause and awaiting the owner’s final approval after applicable review/testing. No PR has been submitted.

## What changed

- `ui/app.js`: a compact bulk panel near parked-car upgrades, using the existing plate boxes, preview and validation. It calculates eligibility from engine data, stages the same individual plate edits the old UI creates, and tracks reversible unsaved bulk actions separately from saved data.
- `ui/styles.css`: seven rules using existing design tokens for the panel, scope selector and counts.
- `tests/test_garage_bulk_plates.py`: Node exercises the actual frontend functions; synthetic saves exercise the existing engine and byte-preservation checks.

No engine, save format, transfer, ownership, inventory or progression code changes are included. Fork-only identity and synchronization files are in a different branch and must not enter this contribution’s upstream diff.

## How to read the change

1. Start with `gaBulkPlateInfo`: the server’s `plateEdit` flag decides whether a car is editable, and draft removals/replacements exclude it. Scope and counts use the save’s vehicles and garage plan. New picks remain unchanged.
2. Read `gaBulkPlateApply`: each changed car receives one ordinary plate draft entry; matching cars produce no redundant edit. It never writes a save or calls a transfer API.
3. Read `gaBulkPlateUndo` and `gaBulkPlateTouch`: the history keeps previous entries and the exact objects it staged. Later individual edits invalidate the older history for that car. Repeated bulk operations can be undone in order. A saved plate edit ends that pending undo history.
4. Follow `gaPlateInput`: bulk typing uses the same capitalization, keyboard movement, paste handling, validation errors and preview, but waits for Apply before staging changes.
5. Compare `gaEdit` and the engine’s `_plan_plates` with upstream. They are unchanged. The new UI produces their existing `{key, from, to}` requests.
6. Review both screenshot sizes and carry out the PS5 checklist. Do not mark the human confirmation in the PR template until a human has actually read, understood and tested the contribution.

## AI disclosure for a future PR

- AI involvement: **All** new implementation, tests and draft description were generated through OpenAI Codex, with system identification **GPT-6**. The exact deployed revision is not exposed in the session.
- AI-modified contribution files: `ui/app.js`, `ui/styles.css`, `tests/test_garage_bulk_plates.py`.
- AI-generated PR description: yes, retained privately for future review; no PR submitted.
- Human understanding/review: pending; the owner is not represented as having read every line.
- Physical console tests: none performed by the agent; results must come from the owner.
- Test results: actual logs and screenshot evidence are kept in the private development record, and CI records its own exact results. The macOS baseline had an upstream send-back timing failure which passed in isolation; never rewrite that original full-run result as a pass.

The same AI tool also authored fork-only maintenance code, docs and the generic SVG mark. Those are outside the bulk-plate contribution.
