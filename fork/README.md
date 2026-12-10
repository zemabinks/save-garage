# Personal development workflow

This fork exists to improve the original Save Garage and to use pending contributions privately. Official releases and support remain with [NotHGM/save-garage](https://github.com/NotHGM/save-garage). The personal app is identified as **Garage Workshop**, with a separate generic garage mark, to comply with NOTICE. The original project, copyright, legal terms and support links remain credited.

## Branches

| Branch | Purpose |
| --- | --- |
| `main` | Clean upstream mirror; fast-forward updates only |
| `develop` | Personal enhanced version and fork-only maintenance; fork default branch |
| `feature/bulk-license-plates` | Independent bulk-plate contribution based on clean upstream |
| `automation/upstream-sync` | Fork-only workflow, identification and maintenance documentation |
| `enhanced/last-known-working` | Last candidate that passed the entire automated compatibility gate |

Never merge fork-only maintenance into a contribution branch. Never force-push over existing work. No upstream PR is submitted automatically.

## Automatic work

The **Upstream compatibility** GitHub Action runs every six hours and can also be started manually. Its permissions are limited to repository contents; it cannot post issues, approve PRs or publish releases. Action dependencies are pinned to verified commit hashes.

It fetches upstream main, fast-forwards the clean mirror only when history allows, compares CONTRIBUTING.md and its PR-pause marker, and lists contribution branches that need upstream updates. It then merges upstream into a detached candidate based on develop, runs the fork synchronization safety tests, the full upstream test suite, and JavaScript syntax checks. Only a passing candidate can advance develop and the last-known-working reference together in an atomic, ordinary push.

A conflict, test failure, diverged mirror or concurrent push preserves the working enhanced references. The Actions summary and downloadable compatibility artifact retain the reason, commit IDs, release metadata and check output. GitHub’s workflow status shows failure when intervention is needed. The workflow never resolves a conflict by discarding either side, bypasses a test, or publishes an unofficial release.

A separate Codex scheduled check reads the private development record and upstream status to follow guideline changes, PR reopening, CI failures and local compatibility. Its registration and verification are recorded privately; this document alone is not evidence that scheduling is enabled.

## Local use and active-session work

The local launcher opens the dedicated personal checkout, separate from the official installed app and the contribution checkout. Application data stays in that checkout’s ignored data folder on the external drive. The launcher can fast-forward to the verified enhanced reference when the app is closed and the checkout is clean. Offline launches keep the existing version; changes and data are preserved.

GitHub Actions runs in GitHub and does not change a running local app. Conflict resolution, rebasing or merging individual contribution branches, interpreting changed requirements, further development, code review and PS5 testing require an active session or a person. Scheduled jobs do not replace physical console tests or final PR approval.

## Current contribution

Bulk plates use `gaPlateField`, upstream validation and individual `{key, from, to}` draft edits. The engine is unchanged. Scope covers all garages or one chosen garage. New picks are deliberately left alone. Unsupported cars and vehicles being removed or replaced are skipped. Placeholder and street-form records retain the existing warning. Undo restores only the latest unsaved bulk operation, preserving later individual edits; saving ends its undo history.

The feature remains **Not tested on a console** and awaits genuine human code and design review. Pull requests are currently paused upstream. Passing automated checks alone does not make it submission-ready.

See [PS5 Pro verification](PS5-PRO-TEST.md) and [AI disclosure and review guide](REVIEW.md).
