# Development checkpoint

Maintain this page in place. Keep local evidence private.

## Verified · 13 December 2026

[7ab33971](https://github.com/zemabinks/save-garage/commit/7ab339711c1132e96cf26e7c9aaff1e9a75509c7) adds consent-based, signed development updates to the existing dialog. [Checks and packages](https://github.com/zemabinks/save-garage/actions/runs/49126974521) passed the Linux, Windows and Intel Mac suites, JavaScript checks and native builds. All four targets passed packaged upgrades, reopening and recovery after a failed first launch with temporary test keys. The Apple Silicon upgrade job needed a retry after a disk image resource error and a runner shortage. The backup retry simulation now uses two explicit busy replies. Its independent test change is 0653e187.

[Windows](https://github.com/zemabinks/save-garage/actions/runs/49132191803) passed installed and portable encryption and decryption in the browser and desktop window with a simulated service. [Both Mac disk images](https://github.com/zemabinks/save-garage/actions/runs/49131891902) matched their respective ZIPs. On one Intel Mac, four warm starts to first state took 892 ms median on dev.2 and 1,079 ms on the candidate. Keep rollback protection when investigating startup cost.

## Next release

[1.60.1-dev.2](https://github.com/zemabinks/save-garage/releases/tag/v1.60.1-dev.2) at d7200d64 remains public. Keep the dev.1 recovery point. The production key is enrolled in the owner’s Mac Keychain. Only the public key is pinned. No production update has been signed or published. Follow the [owner procedure](desktop/UPDATES.md) after release authorization. Existing users need a first manual install to establish trust. The updater replaces the engine and interface while keeping the launcher.

Keep [PR #391](https://github.com/NotHGM/save-garage/pull/391) independent. Clean main matches upstream 4232e85d. Live console transfers, Xbox and the [PS5 Pro check](PS5-PRO-TEST.md) remain unverified.
