# Development build updates

This is the update channel for zema’s [Save Garage fork](https://github.com/zemabinks/save-garage/releases). The upstream editor and the [lamp tint contribution](https://github.com/NotHGM/save-garage/pull/391) are independent.

## What users need to know

**Released builds through 1.60.1-dev.2 require manual updates.** They can’t establish a new trust key from GitHub. Download the first release with a verified fork key manually. A trusted build can offer installation only for a newer signed release.

On a supported installation, **Check automatically** looks for a newer development build at startup and every six hours. **Later** dismisses the prompt for this session. **Skip this version** remembers your choice. **Download and install** obtains and verifies just the matching package in the background. You can cancel during the download. Finish and save your work in every window before choosing **Restart**.

Windows installed and portable builds use the x64 ZIP. macOS uses the Intel or Apple Silicon ZIP matching the running engine. Linux x64 uses the tarball. Browser mode updates the local engine that serves the page. A versioned engine and UI start through the original launcher. The system’s installer or app-bundle version can still show the original launcher version. Use the version button in the editor to see the running build.

The original launcher and desktop window stay in place. A launcher change requires a full download. Read-only locations, translocated Mac apps and unsupported environments also require manual installation. Never disable OS protections to install an update. Avoid moving the launcher separately from its updates folder.

If the new engine fails its first health check, the launcher reopens the prior engine. A rejected download leaves the existing version selected. After a successful restart, the new engine removes the signed copy it replaced. The launcher's original bundled engine stays available for recovery. Keep opening the same launcher or shortcut.

The first five development releases after 1.63.1-dev.1 also check for older installations left in this launcher's update directory. You can skip releases during this period. After the fifth, ordinary replacement continues without searching for historical copies. The updater remembers new downloads so it can also retire a skipped download when a newer one succeeds. The check leaves modified or unrecognized packages in place. It never searches Downloads, other app installations, the official editor, or personal data folders. Copies you installed manually outside the managed update directory remain separate.

## Release owner

1. The separate Mac utility **Update Setup** uses [CryptoKit and Keychain](https://developer.apple.com/documentation/cryptokit/storing-cryptokit-keys-in-the-keychain). It is never bundled with the editor. On first setup, choose **Set Up Updates**. The private key stays in the owner’s local Keychain. The adjacent `Update public key.txt` contains only the public hex. Preserve this Mac’s Keychain and the utility. Signing on a new Mac requires access to the original identity. If it is lost or compromised, stop signing and ship a new trusted launcher manually.
2. Only the public key belongs in `fork/desktop/fork_channel.py`. Independently confirm its SHA-256 fingerprint. The enrolled fingerprint is `b50d498f2dfd72637725ecb159d76435bd5548deed7c5ca8624765c9ec83195e`. Never grant a workflow access to the signing key.
3. Build from the reviewed fork commit. Run the full compatibility and native release gates in [the packaging guide](README.md). Run **Development downloads** with **test_upgrades** enabled. This builds two disposable versions in a separate clone using a temporary key and loopback feed. It checks that a successful restart retires a prior signed installation and a failed restart preserves it. Only test screenshots are retained from that job. Never distribute its fixtures. For local reproduction install the build dependencies and GUI test driver from the workflow and run `python3 fork/desktop/check-upgrade.py`.

   Both release workflows use the fork's published development tags to set `legacyCleanup` in the packaged build record. Drafts, test runs, version gaps and individual users' update counts do not consume releases. Local test builds default to ordinary replacement. Before signing, check that all four targets have the expected value. If another release was published during packaging, recheck the count and rebuild if the flag would change.
4. Check the actual release downloads, platform, source commit, provenance and build records independently before signing. Keep the existing source archive and verification assets. Copy the four release archives, `BUILD-INFO.json` and reviewed notes to offline staging. Confirm compatibility with the original launcher. If a launcher or storage migration is required, use a manual release and a new protocol. Never sign conflicting builds under the same version.
5. Keep the matching paired-editor artifact in private staging. Set `UI_EVIDENCE` to the directory containing `ui-compatibility.json` and `paired-ui.json`. Both `prepare` and `sign` recheck the reports, the staged version, reviewed source record and integrated HGM history locally. The checkout needs the reviewed commit and the verified `upstream/main` tracking ref. If you omit `--compatibility`, both commands look in `$RELEASE/paired-editor`. Leave these reports out of the public downloads.
6. On the owner’s Mac, use **Sign Update** for the reviewed release. Set `OWNER_APP` to the installed, trusted `Sign Update.app` outside the staging folder. The command creates the list, checks all four packages, opens the macOS approval prompt for this version and verifies the result. The owner checks the version and authenticates in macOS. No file selection is needed. Stop on any failure. A cancelled request can be retried with the same files. Use `verify` for an existing signature.

```sh
python3 fork/desktop/sign_updates.py sign "$RELEASE" --compatibility "$UI_EVIDENCE" --owner-app "$OWNER_APP" --version "$VERSION" --commit "$REVIEWED_COMMIT" --notes "$NOTES"
```

If the companion is unavailable, the original **Update Setup** remains a fallback. Use `prepare` for a new list, choose the reviewed file in Update Setup and run `verify` with the same arguments. Both commands omit `--owner-app`. Never replace an existing signature or generate a new identity to resolve a Keychain prompt.

7. Transfer only `GarageDevBuild-updates.json` and `GarageDevBuild-updates.json.sig` back to the draft as additional assets. Verify the draft bytes, signature, release tag and source again. Test an upgrade from the prior trusted build in isolation before authorized publication. Keep the last working release. The update signature authenticates the development channel. Apple notarization and Windows publisher signing require their own credentials.

## When a platform is delayed

All four platforms remain the default. For an explicitly approved partial release, collect the same source, UI, native, upgrade, recovery and download checks for each included platform. Stop on any shared failure. Record the sorted target names in updateTargets in BUILD-INFO.json and include only their packages. Pass the same names to --targets when preparing, signing and verifying. The approval prompt lists the platforms. Devices without a matching archive keep their existing installation.

List delayed platforms in the release notes and label any older download with its actual version. Keep signed manifests immutable. Use a newer development version for a later release that adds a delayed platform.

## Implementation and limits

The adapter uses the existing updater’s check thread, bounded transport, Ed25519 verifier, archive limits, file lock, journal writes, startup health probe and dialog. It selects published numeric development tags from the [fork release feed](https://docs.github.com/en/rest/releases/releases#list-releases). Download paths are derived locally. Signed metadata binds the repository, protocol, version, package size, SHA-256 and installed contents. The native Mac bundle must also pass strict local verification.

A small supervisor starts the engine with a [fresh PyInstaller environment](https://pyinstaller.org/en/stable/common-issues-and-pitfalls.html#using-sys-executable-to-spawn-subprocesses). Windows and Linux use `.garage-updates` inside the installation. Mac uses a hidden sibling folder named after the app. A same-volume staging directory isolates incomplete downloads. The active pointer changes only after the new process signals readiness and its authenticated state reports the expected version with a complete UI. The new engine checks this pointer and its own executable path before cleanup, so existing signed launchers can keep using protocol 1. Each older candidate must match its signed package, platform and contents. Recovery selects code only. No restore of user data is attempted. The health check cannot certify every workflow, physical console or later crash.

The separate [owner utilities](ReleaseOwner.swift) use [macOS Keychain Services](https://developer.apple.com/documentation/technotes/tn3137-on-mac-keychains). The direct companion accepts the exact path, version, SHA-256 and public key from the release tool. It checks them against the local public key and all four archives before asking for [device-owner authentication](https://developer.apple.com/documentation/localauthentication/lacontext/evaluatepolicy(_:localizedreason:reply:)). It rechecks the approved content before writing. The first use may also require [Keychain access](https://support.apple.com/en-gb/guide/mac-help/kychn002/26/mac/26). Signing leaves publication as a separate step.

Build the direct companion as a standalone AppKit app from `ReleaseOwner.swift` with `-D DIRECT_SIGNING` and executable `Contents/MacOS/SignUpdate`. Keep it beside the enrolled `Update public key.txt` and preserve the original setup utility. Use only a reviewed, locally built and code-signed companion. The default build remains Update Setup. Build isolated fixtures with `-D OWNER_FIXTURE` alone. These tools stay outside the distributed editor. The upstream release signer and channel remain unchanged.
