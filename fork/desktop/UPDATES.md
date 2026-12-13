# Development build updates

This is the update channel for [zemabinks/save-garage](https://github.com/zemabinks/save-garage/releases). The upstream editor and the [lamp tint contribution](https://github.com/NotHGM/save-garage/pull/391) are independent.

## What users need to know

**Released builds through 1.60.1-dev.2 require manual updates.** They can’t establish a new trust key from GitHub. Download the first release with a verified fork key manually. A trusted build can offer installation only for a newer signed release.

On a supported installation, **Check automatically** looks for a newer development build at startup and every six hours. **Later** dismisses the prompt for this session. **Skip this version** remembers your choice. **Download and install** obtains and verifies just the matching package in the background. You can cancel during the download. Finish and save your work in every window before choosing **Restart**.

Windows installed and portable builds use the x64 ZIP. macOS uses the Intel or Apple Silicon ZIP matching the running engine. Linux x64 uses the tarball. Browser mode updates the local engine that serves the page. A versioned engine and UI start through the original launcher. The system’s installer or app-bundle version can still show the original launcher version. Use the version button in the editor to see the running build.

The original launcher and desktop window stay in place. A launcher change requires a full download. Read-only locations, translocated Mac apps and unsupported environments also require manual installation. Never disable OS protections to install an update. Avoid moving the launcher separately from its updates folder.

If the new engine fails its first health check, the launcher reopens the prior engine. A rejected download leaves the existing version selected. If you need a fresh install, quit and use a separate writable installation directory. Keep your GarageDevBuild application data, backups, custom model folders and presets intact.

## Release owner

1. The separate Mac utility **Update Setup** uses [CryptoKit and Keychain](https://developer.apple.com/documentation/cryptokit/storing-cryptokit-keys-in-the-keychain). It is never bundled with the editor. On first setup, choose **Set Up Updates**. The private key stays in the owner’s local Keychain. The adjacent `Update public key.txt` contains only the public hex. Preserve this Mac’s Keychain and the utility. Signing on a new Mac requires access to the original identity. If it is lost or compromised, stop signing and ship a new trusted launcher manually.
2. Only the public key belongs in `fork/desktop/fork_channel.py`. Independently confirm its SHA-256 fingerprint. The enrolled fingerprint is `b50d498f2dfd72637725ecb159d76435bd5548deed7c5ca8624765c9ec83195e`. Never grant a workflow access to the signing key.
3. Build from the reviewed fork commit. Run the full compatibility and native release gates in [the packaging guide](README.md). Run **Development downloads** with **test_upgrades** enabled. This builds two disposable versions in a separate clone using a temporary key and loopback feed. Only test screenshots are retained from that job. Never distribute its fixtures. For local reproduction install the build dependencies and GUI test driver from the workflow and run `python3 fork/desktop/check-upgrade.py`.
4. Check the actual release downloads, platform, source commit, provenance and build records independently before signing. Keep the existing source archive and verification assets. Copy the four release archives, `BUILD-INFO.json` and reviewed notes to offline staging. Confirm compatibility with the original launcher. If a launcher or storage migration is required, use a manual release and a new protocol. Never sign conflicting builds under the same version.
5. Prepare a release list on the owner’s machine. Substitute the reviewed release folder, full commit, version and notes. Open **Update Setup**, choose **Choose Release…** and select the generated JSON. Check the version and confirm with macOS. Run the verification command before distributing anything. The private key never goes into Python.

```sh
python3 fork/desktop/sign_updates.py prepare "$RELEASE" --version "$VERSION" --commit "$REVIEWED_COMMIT" --notes "$NOTES"
# Approve this release in Update Setup.
python3 fork/desktop/sign_updates.py verify "$RELEASE" --version "$VERSION" --commit "$REVIEWED_COMMIT" --notes "$NOTES"
```

6. Transfer only `GarageDevBuild-updates.json` and `GarageDevBuild-updates.json.sig` back to the draft as additional assets. Verify the draft bytes, signature, release tag and source again. Test an upgrade from the prior trusted build in isolation before authorized publication. Keep the last working release. The update signature authenticates the development channel. Apple notarization and Windows publisher signing require their own credentials.

## Implementation and limits

The adapter uses the existing updater’s check thread, bounded transport, Ed25519 verifier, archive limits, file lock, journal writes, startup health probe and dialog. It selects published numeric development tags from the [fork release feed](https://docs.github.com/en/rest/releases/releases#list-releases). Download paths are derived locally. Signed metadata binds the repository, protocol, version, package size, SHA-256 and installed contents. The native Mac bundle must also pass strict local verification.

A small supervisor starts the engine with a [fresh PyInstaller environment](https://pyinstaller.org/en/stable/common-issues-and-pitfalls.html#using-sys-executable-to-spawn-subprocesses). Windows and Linux use `.garage-updates` inside the installation. Mac uses a hidden sibling folder named after the app. A same-volume staging directory isolates incomplete downloads. The active pointer changes only after the new process signals readiness and its authenticated state reports the expected version with a complete UI. The rollback pointer selects code only. No restore of user data is attempted. The health check cannot certify every workflow, physical console or later crash.

The separate [owner utility](ReleaseOwner.swift) uses [macOS Keychain Services](https://developer.apple.com/documentation/technotes/tn3137-on-mac-keychains). It requests device-owner authentication to sign a release. Its fixture target uses only in-memory test keys. Build the production helper as a standalone AppKit application without the OWNER_FIXTURE flag. Retain the same application identity and verify Keychain access before replacing it. The upstream release signer and default channel remain unchanged.
