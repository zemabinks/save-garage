# Development checkpoint

Maintain this page in place. Record the last verified revision, decisions, open evidence and next step. Keep machine-specific evidence private.

## Verified baseline · 13 December 2026

[1.60.1-dev.2](https://github.com/zemabinks/save-garage/releases/tag/v1.60.1-dev.2) at d7200d64 uses upstream 4232e85d. [Source and packages](https://github.com/zemabinks/save-garage/actions/runs/49105012949/attempts/2), [Mac images](https://github.com/zemabinks/save-garage/actions/runs/49114321799) and [Windows app and browser](https://github.com/zemabinks/save-garage/actions/runs/49114306994) passed. Keep the dev.1 recovery tag. The original Mac retry test passed on rerun. Review the separate deterministic fixture at 0653e187 during the next integration. Live transfers and the [PS5 Pro check](PS5-PRO-TEST.md) remain unverified.

## Active work

The [updater branch](https://github.com/zemabinks/save-garage/tree/fork/signed-updates-1601) reuses the upstream dialog, verifier and transport. The owner enrolled a separate Keychain identity. Only its public key is pinned. Keep [release approval](desktop/UPDATES.md) separate from building. No production release has been signed or published with this channel.

[Disposable upgrade tests](https://github.com/zemabinks/save-garage/actions/runs/49119442046) exercised browser restart and failed-launch recovery on Windows, Linux and both Mac architectures, plus the native Windows and Mac windows. Intel completed the test but the screenshot upload hit a DNS error. Re-run the gates on the final candidate with the pinned key, localized labels and small-screen fixes. Preserve PR #391 independently.
