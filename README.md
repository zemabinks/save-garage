# Vehicle sharing and Studio review

Three independent changes against [Save Garage 1.62.0](https://github.com/NotHGM/save-garage/tree/d0767100bb1b1a8817f36f81c9ddcfd7abe74407) by NotHGM. Click a title to read its diff. Each patch can be reviewed or applied on its own.

[Isolated test runs](https://github.com/zemabinks/save-garage/actions/runs/49435702047) · [Contribution guidelines](https://github.com/NotHGM/save-garage/blob/main/CONTRIBUTING.md)

Screenshots show the original Save Garage UI rendered with synthetic cars in Chrome. Clipboard permissions and model completion were controlled for repeatability. A separate Mac WebKit check exercised the event timing and the scrolling behavior. No personal saves, live accounts or physical consoles were used. AI-assisted code, tests and descriptions by OpenAI Codex (GPT-6).

## Review order

Each title opens the proposed PR description, test evidence and limits. These are drafts awaiting human review and the reopening of upstream contributions.

| Change | Linux suite | Check |
| --- | ---: | --- |
| [Copy code](copy-PR.md) | 6862 passed | Test a delayed response and clipboard denial. |
| [Studio list](scroll-PR.md) | 6862 passed | Scroll during a model load, then let it finish. |
| [Stored vehicles](storage-PR.md) | 6864 passed | Compare parked, personal and phone-list entries. |

Every new regression test caught a problem on the original code. The runs used the public translation keys from upstream history and a compatible Pillow version. See each draft for the command, complete counts and screenshots.

## [Keep the vehicle clipboard write inside the user gesture on WebKit](https://github.com/zemabinks/save-garage/commit/5ed9a74319cac0840067e4c07374769acd8c87ea)

With a delayed response, a clipboard restricted to the click rejected the old copy request. The patch started writing during the click and supplied the exact 82-character code when it arrived. Denying all writes opened the selectable code below.

**Before**

![Before](before-copy.png)

**After**

![After](copy-copy.png)

**If clipboard access is blocked**

![Selected code](copy-blocked.png)

## [Keep the Studio vehicle list in place while models load](https://github.com/zemabinks/save-garage/commit/b27ca67a0c3e7f410c81ec509f8f3197a3171ea6)

Focus Comet 20 while Comet 01 is loading. Let the model finish. On the left the list jumps to the first car. On the right Comet 20 stays in focus at the same scroll position (805 px). A separate narrow WebKit check retained 415 px of horizontal scroll.

| While loading | Original after load | Patched after load |
|---|---|---|
| ![Comet 20](scroll-start.png) | ![Back to first car](before-loaded.png) | ![Focus retained](scroll-loaded.png) |

## [Share saved builds for eligible personal and phone-list vehicles](https://github.com/zemabinks/save-garage/commit/dea78b3541ec7f6e51692525e90375f8712c8935)

Comet 01 is parked. Comet 02 is personal and Comet 03 is from the phone list. Both have a parts record. Comet 04 still cannot be shared because it has no record. These screenshots use simulated availability. The engine tests separately cover code and file export, import into a second synthetic save and refusal cases.

**Before**

![Before](before-storage.png)

**After**

![After](storage-storage.png)

