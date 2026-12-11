# Save Garage contribution workflow

This is `zemabinks/save-garage`, a contribution and development fork of [NotHGM/save-garage](https://github.com/NotHGM/save-garage). Work here develops, tests and prepares improvements for eventual upstream integration. Official authorship, releases and support remain with NotHGM. The owner authorized clearly unofficial development downloads on 10 December 2026; [distribution details](desktop/README.md) document their separate name/icon, isolated data and verification.

The personal app has only generic **Development build** identification, a subtitle saying **Save Garage contributions · unofficial**, and a neutral code icon. It clearly states that it is modified and is not made, checked or supported by NotHGM. The mandatory attribution, all copyright and credits, and [official support](https://savegarage.dev/support) stay visible.

[NOTICE](../NOTICE) requires a different name and logo for distributed modified versions. Clean upstream and independent contribution source branches preserve the original branding for review and eventual integration. They are not independent application distributions; do not package or distribute them under the official marks. Fork-only identification belongs only in the development/maintenance branches. No trademark permission or exception is inferred from keeping a source contribution branch.

## Branches

| Branch | Purpose |
| --- | --- |
| `main` | Clean upstream mirror; fast-forward updates only |
| `develop` | Combined contributions for personal development/testing and fork-only maintenance; fork default branch |
| `feature/bulk-license-plates` | Independent bulk-plate contribution based on clean upstream |
| `feature/editor-preview` | Independent save-free access to the actual Edit pages, based on clean upstream |
| `feature/car-editor-studio` | Independent expcodes Car Editor integration and optional local model setup |
| `fork/downloadable-builds` | Fork-only native packaging; no packaging/identity changes enter feature branches |
| `automation/upstream-sync` | Fork-only workflow, identification and maintenance documentation |
| `enhanced/last-known-working` | Last candidate that passed the entire automated compatibility gate |

Never merge fork-only maintenance into a contribution branch. Never force-push over existing work. No upstream PR is submitted automatically.

## Automatic work

The **Upstream compatibility** GitHub Action runs every six hours and can also be started manually. Its permissions are limited to repository contents; it cannot post issues, approve PRs or publish releases. Action dependencies are pinned to verified commit hashes.

It fetches upstream main, fast-forwards the clean mirror only when history allows, compares CONTRIBUTING.md and its PR-pause marker, and lists contribution branches that need upstream updates. It then merges upstream into a detached candidate based on develop, runs the fork synchronization safety tests, the full upstream test suite, and JavaScript syntax checks. Only a passing candidate can advance develop and the last-known-working reference together in an atomic, ordinary push.

A conflict, test failure, diverged mirror or concurrent push preserves the working enhanced references. The Actions summary and downloadable compatibility artifact retain the reason, commit IDs, release metadata and check output. GitHub’s workflow status shows failure when intervention is needed. The workflow never resolves a conflict by discarding either side, bypasses a test, or publishes an unofficial release.

A separate Codex check runs every twelve hours and reads the private development record, NotHGM/save-garage and expcodes/save-garage commits and releases. It follows guideline changes, PR reopening, CI failures and local compatibility, and prepares isolated candidates when updates need integration. It does not publish releases or submit upstream PRs automatically. Its registration and verification are recorded privately; this document alone is not evidence that scheduling is enabled.

## Local use and active-session work

The local launcher opens the dedicated personal checkout, separate from the official installed app and the contribution checkout. Application data stays in that checkout’s ignored data folder on the external drive. The launcher can fast-forward to the verified enhanced reference when the app is closed and the checkout is clean. Offline launches keep the existing version; changes and data are preserved.

GitHub Actions runs in GitHub and does not change a running local app. Conflict resolution, rebasing or merging individual contribution branches, interpreting changed requirements, further development, code review and PS5 testing require an active session or a person. Scheduled jobs do not replace physical console tests or final PR approval.

## Current contributions

Bulk plates use `gaPlateField`, upstream validation and individual `{key, from, to}` draft edits. The engine is unchanged. Scope covers all garages or one chosen garage. New picks are deliberately left alone. Unsupported cars and vehicles being removed or replaced are skipped. Placeholder and street-form records retain the existing warning. Undo restores only the latest unsaved bulk operation, preserving later individual edits; saving ends its undo history.

Save-free Editor Preview opens the actual Edit application against a deterministic, built-in example generated entirely in memory. It reuses the original pages, categories, controls and pictures. Example edits remain isolated in memory; save, export and transfer are disabled. No sign-in, pairing, download or personal save is needed. Its contribution branch contains no bulk-plate or fork-only branding changes.

The 1.57 integration retains HGM’s updated Car Editor Studio and the optional external HQ editor in the same Garage tab. Both modes share car drafts while retaining their respective presets in application data. See [Studio and model installation](../docs/CAR-EDITOR-STUDIO.md).

The bulk-plate feature remains **Not tested on a console** and awaits genuine human code and design review. Pull requests are currently paused upstream. Passing automated checks alone does not make it submission-ready.

See [PS5 Pro verification](PS5-PRO-TEST.md) and [AI disclosure and review guide](REVIEW.md).
