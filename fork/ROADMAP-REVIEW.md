# Reviewing the 1.67 development changes

The private development stack sits on the 1.67 integration. Keep the release and contribution histories separate. Read [NOTICE](../NOTICE), [LICENSE](../LICENSE), [CREDITS](../CREDITS.md) and [CONTRIBUTING](../CONTRIBUTING.md) before adapting a change. The existing unofficial identity and updater still apply.

## Where the work comes from

- [NotHGM and Save Garage contributors](https://github.com/NotHGM/save-garage) provide the editor, engine, catalogue, import checks, share formats, viewers and data. Preserve their evidence notes and the original dataset and asset credits. The controls here use the existing editor and its staging rules.
- The Garage builds on expcodes’ merge work, the [integrated Studio](https://github.com/NotHGM/save-garage/pull/329) and the existing contributors’ work on model loading, choice visibility and selection. Check [the list focus fix](https://github.com/NotHGM/save-garage/pull/478) and [lamp tint rows](https://github.com/NotHGM/save-garage/pull/391) before proposing a related fix.
- [NexusRisen’s Vice Custom](https://github.com/NexusRisen/Vice-Custom/tree/7c92bbc0c690a42e2edf660705ac2ba9baa4c827) informed the editing header, privacy controls, history, inventory and radio work. These implementations use Save Garage’s native mechanisms. The radio list uses matching identifiers and retains an experimental gate. Also see NexusRisen’s existing [Wardrobe](https://github.com/NotHGM/save-garage/pull/118) and [police vehicle](https://github.com/NotHGM/save-garage/pull/132) work.
- The catalogue comparison considered Vice Custom and Boyley1996’s work. No external wardrobe cache or extra map dataset is bundled here. Earlier observations about optional sender balances credited to trulow remain outside the money editor’s write path.
- The [clock discussion](https://github.com/NotHGM/save-garage/issues/522) by StackTheFennec and NotHGM informs the warning about earlier times. Clock controls keep the existing date and time semantics. They do not reschedule timers.

## Review boundaries

1. Review paired clock input validation on its own. Review shortcuts and the earlier-time warning separately. Test both invalid input orders and correction without saving.
2. Review header actions and the pending bar separately. Check a clean slot, edited slot, session change, error and save prompt. The fork’s local export path needs adaptation for upstream.
3. Review Studio layout independently of rendering. Reuse the host’s existing assembly, asset grant and controller rules. Check both appearances, missing assets and switching cars during loading.
4. Separate display-only changes from save writes. Keep eligibility, experimental checks and read-back for fleet and station changes. A successful preview provides no write authority.
5. Keep save labels, manual checkpoints and transfer diagnostics separate. A receipt requires a confirmed transfer. A locally saved copy alone gives no such assurance.
6. Keep [Community Creations](community/README.md) isolated. The library stores local creations without the service. Only approved metadata and portable data may be shared. The client computes preview details from the receiving installation. Models, account data and save files do not belong in submissions.

## Verification limits

A vehicle preview uses the closest available configuration and mapped pieces. Paint, nonvisual choices and unsupported parts can differ. The outfit view requires available garment models and does not apply the rest of a character preset. A game console must confirm game behaviour. Local web tests cannot establish native packaging, upgrade or signing results.

For each upstream proposal, recheck current upstream and prior discussions, reproduce the issue on a clean upstream revision, add a focused regression and run the complete suite there. Include before and after evidence, exact commands and totals, model disclosure and human review. Keep private captures, unpublished assets and experimental services out of the patch.
