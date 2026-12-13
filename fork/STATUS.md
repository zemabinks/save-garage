# Development checkpoint

Maintain this page in place. Record the last verified revision, decisions, open evidence and next step. Keep machine-specific evidence private.

## Verified baseline · 13 December 2026

[1.60.1-dev.2](https://github.com/zemabinks/save-garage/releases/tag/v1.60.1-dev.2) at d7200d64 uses upstream 4232e85d. [Source and packages](https://github.com/zemabinks/save-garage/actions/runs/49105012949/attempts/2), [Mac images](https://github.com/zemabinks/save-garage/actions/runs/49114321799) and [Windows app and browser](https://github.com/zemabinks/save-garage/actions/runs/49114306994) passed. Keep the dev.1 recovery tag. The original Mac retry test passed on rerun. Review the separate deterministic fixture at 0653e187 during the next integration. Live transfers and the [PS5 Pro check](PS5-PRO-TEST.md) remain unverified.

## Active work

Adapt the upstream updater for the fork. Released builds only notify. Preserve manual downloads until a separate signing identity is provisioned and actual upgrade and rollback tests pass. Start with the packaging overrides and native launchers. Keep PR #391 independent.
