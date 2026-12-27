# Save Garage contribution workflow

This is zema’s contribution and development fork of [NotHGM/save-garage](https://github.com/NotHGM/save-garage). Work here develops, tests and prepares improvements for eventual upstream integration. Official authorship, releases and support remain with NotHGM. The owner authorized clearly unofficial development downloads on 10 December 2026; [distribution details](desktop/README.md) document their separate name/icon, isolated data and verification.

The personal app keeps the **Development build** name, a subtitle saying **zema’s Save Garage fork · unofficial**, and a neutral code icon. It clearly states that it is modified and is not made, checked or supported by NotHGM. The mandatory attribution, all copyright and credits, and [official support](https://savegarage.dev/support) stay visible.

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

The [UI compatibility procedure](UI-COMPATIBILITY.md) applies to every sync. It covers both designs and the fork's own controls. An unresolved control change, an inaccessible action or missing browser evidence blocks the candidate. Keep the original action usable in context while adapting the design.

The **Upstream compatibility** GitHub Action runs every six hours and can also be started manually. Its permissions are limited to repository contents; it cannot post issues, approve PRs or publish releases. Action dependencies are pinned to verified commit hashes.

It fetches upstream main, fast-forwards the clean mirror only when history allows, compares CONTRIBUTING.md and its PR-pause marker, and lists contribution branches that need upstream updates. It then merges upstream into a detached candidate based on develop, runs the fork synchronization safety tests, the full upstream test suite, and JavaScript syntax checks. Only a passing candidate can advance develop and the last-known-working reference together in an atomic, ordinary push.

A conflict, test failure, diverged mirror or concurrent push preserves the working enhanced references. The Actions summary and downloadable compatibility artifact retain the reason, commit IDs, release metadata and check output. GitHub’s workflow status shows failure when intervention is needed. The workflow never resolves a conflict by discarding either side, bypasses a test, or publishes an unofficial release.

A separate Codex check runs hourly while the Mac is available and reads the private development record, NotHGM/save-garage and expcodes/save-garage commits and releases. It follows guideline changes, PR reopening, CI failures and local compatibility, and prepares isolated candidates when updates need integration. It does not publish releases or submit upstream PRs automatically. Its registration and verification are recorded privately; this document alone is not evidence that scheduling is enabled.

## Local use and active-session work

The local launcher opens the dedicated personal checkout, separate from the official installed app and the contribution checkout. Application data stays in that checkout’s ignored data folder on the external drive. The launcher can fast-forward to the verified enhanced reference when the app is closed and the checkout is clean. Offline launches keep the existing version; changes and data are preserved.

GitHub Actions runs in GitHub and does not change a running local app. Conflict resolution, rebasing or merging individual contribution branches, interpreting changed requirements, further development, code review and PS5 testing require an active session or a person. Scheduled jobs do not replace physical console tests or final PR approval.

## Current contributions

### Change plates on many cars

Open **Garage → Your garages → Change plates on many cars**. The two boxes represent the left and right sides of the emblem. Use 1–3 letters or numbers per side. The editor adds the spaces. Type in the two boxes or paste a complete plate into either one.

| Input | Result |
| --- | --- |
| Paste `ab123` or `AB 123` | AB ◉ 123 |
| Paste `A1`, `AB` or `2F` into empty boxes | A ◉ 1, A ◉ B or 2 ◉ F |
| Type `AB` on the left | Both letters stay together. Enter the right side or choose **Use A ◉ B**. |
| Paste `2F2F` | 2 ◉ F2F. Choose **Use 2F ◉ 2F** for equal halves, or paste `2F 2F`. |
| Paste `PARTYGRL` | One row across the emblem. Seven characters also work in the editor and remain unverified on PS5. |

**Clear text** keeps each vehicle’s own registration. The gallery examples are never copied into a save. Text edits work with Experimental off. Turn it on to change the design or frame independently. Use the keep options to leave either part alone.

Filter designs by name or group. Garage and class select which cars are in scope. Use **Select all**, **Select none** or individual checkboxes within that scope. Check the change count and expand the skipped list before applying. Cars being removed or replaced are excluded. The game may reset placeholder and street plates.

Applying stages ordinary per-car changes. **Undo** backs out one unsaved batch at a time and respects later individual edits. **Save edits** writes the staged changes and ends the Undo history. Keep a backup before trying experimental parts.

The catalogue currently has 94 designs. 87 support live comparisons. The seven dealer graphics show **Artwork only** because the pictures lack a reliable area for registration text. This label describes a preview limitation. It makes no claim about what the game will display. New unreviewed graphics use the same fallback.

The preview uses the existing thumbnails with their sample characters masked. When available, the optional local model library supplies clean backgrounds. No model download is required. Lettering and masked areas are approximations. The engine still uses [upstream’s plate format](https://github.com/NotHGM/save-garage/issues/161). The upstream [plate notes](https://github.com/NotHGM/save-garage/blob/4232e85db6fc4a2ecd35e8611f61f68902dd7c8b/docs/API.md#L2166-L2181) record PS5 Pro tests of `2F 2F` and `PARTYGRL`. This fork’s [console checklist](PS5-PRO-TEST.md) remains open.

### Other contributions

Save-free Editor Preview opens the actual Edit application against a deterministic, built-in example generated entirely in memory. It reuses the original pages, categories, controls and pictures. Example edits remain isolated in memory; save, export and transfer are disabled. No sign-in, pairing, download or personal save is needed. Its contribution branch contains no bulk-plate or fork-only branding changes.

The 1.59 integration uses the official Car Editor Studio, including its standard and high-quality model modes. The fork adds managed model installation and preserves both preset formats in application data. See [Studio and model installation](../docs/CAR-EDITOR-STUDIO.md).

The bulk-plate feature remains **Not tested on a console** and awaits genuine human code and design review. Pull requests are currently paused upstream. Passing automated checks alone does not make it submission-ready.

See [PS5 Pro verification](PS5-PRO-TEST.md) and [AI disclosure and review guide](REVIEW.md).
