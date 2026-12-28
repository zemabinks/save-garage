# Unofficial development downloads

The owner explicitly authorized downloadable development releases on 10 December 2026. This replaces the earlier no-release policy. The project remains a contribution fork of NotHGM/save-garage; it is not marketed as a competing editor. Original project: https://github.com/NotHGM/save-garage. Support: https://savegarage.dev/support.

Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)

The distributed modified app is named **Garage Development Build**, with the existing neutral code-brackets icon. This is minimal unofficial identification required by NOTICE. Main and independent feature/fix branches retain upstream branding for contribution review. Copyright, NOTICE, credits and official support links are preserved. Car Editor Studio remains credited to expcodes.

## Downloads and use

Development downloads are at https://github.com/zemabinks/save-garage/releases. They are explicitly marked prerelease and experimental. Physical PS5 Pro testing and genuine human review are pending. Nobody should treat automated checks as console verification or NotHGM approval.

- Windows x64: a portable zip and a per-user setup.exe installer. Open GarageDevBuild.exe; Python is bundled.
- macOS: separate Intel x64 and Apple Silicon arm64 .app downloads, supplied as zip and DMG. Drag Garage Development Build.app into Applications, then open it. Python is bundled.
- Linux x64: extract the tar.gz and open GarageDevBuild. Built on Ubuntu 22.04; curl and the upstream documented PS5 network permissions are needed for transfer.

macOS builds are ad-hoc signed for bundle integrity, **not Apple-notarized**. Windows builds have **no trusted publisher certificate**. Do not describe them as signed official Save Garage releases. Build/startup/API smoke tests run on each native platform; this does not establish support on every older OS version or real-console transfer success.

On macOS the editor opens in a dedicated WebKit window with a Dock icon. View → Open in Browser opens the same session in your default browser. Windows uses WebView2. Linux opens the default browser. It includes bulk plates, the actual save-free Edit preview and Car Editor Studio. Models are stored separately from the desktop packages. Choose **Download models → Ra1nbox** for automatic setup, or **MEGA.nz** for a browser download followed by **Import models → Choose ZIP**. Windows and Mac users can also pick an extracted model folder. **Download ZIP** is available even when the current library is installed. The dialog shows the current download size and space required on the selected drive. Choose a destination with the native folder picker (or type a path), confirm it, and the app downloads, verifies and installs the pack there. The chosen library holds the cache and extracted files. Reconnect removable storage before using those models. **Storage and credits → Remove cached ZIP** frees the compressed archive while keeping installed models. Choose Preview the editor to explore without connecting or opening a personal save.

Runtime data is under a separate GarageDevBuild user application-data folder (Application Support on macOS, LOCALAPPDATA on Windows, XDG_DATA_HOME or ~/.local/share on Linux). It never replaces the official SaveGarage profile. Do not delete the data folder while upgrading. Releases through 1.60.1-dev.2 use manual updates. See the [development updater and owner procedure](UPDATES.md) for the initial manual install, supported channels, signature checks and rollback.

## Building and verification

**Development downloads** is a manual workflow. Enter the exact build version and leave all four platforms selected for an ordinary release. Each platform runs its full source and fork suites independently. The shared editor check exercises the original and packaged UI in both designs. It can be retried without repeating the source suites.

A native job starts when its own source suite and the shared editor check pass. It runs the requested upgrade and rollback checks on the same host as packaging. Keep upgrade tests enabled for distribution. Source-only runs never upload installers. Intel uses macOS 15 by default. The Intel source check can also use macOS 26. The Apple Silicon and Intel steps verify the machine and Python architecture.

If one platform encounters a runner outage, retain the successful artifacts. Retry only failed jobs or select the affected platform on the same commit with the same version and verification settings. Check the actual results, revision, artifact digests and evidence for each target before signing. Fix shared failures before distribution. A skipped job or a missing package is never a pass.

Each executable starts against fresh disposable data and exercises the real model endpoint and in-memory example/garage; example mutation and official-update installation must be refused. Windows also installs, runs and uninstalls its actual installer in CI. A failed gate does not produce an authorized public release.

Build locally using Python 3.12, requirements.txt and requirements-build.txt, then `python fork/desktop/build.py --version 1.60.1-dev.2` on the target OS. Generated packages are under build_out/fork/release. Build overlays are deterministic, assert the upstream source they replace, and affect only a generated staging folder. No feature or engine source is rewritten. PyInstaller bundles the tracked engine/UI/vendor files and runtime dependencies; model packs, saves, config, relay credentials, local evidence and caches are excluded.

Releases include SHA256SUMS.txt, build/source metadata, license notices and a matching full source archive/tag including all packaging overlays. SHA-256 files establish download integrity; they are not NotHGM signatures or OS vendor notarization. Release publishing uses the authenticated owner after all native artifacts and compatibility reports are verified; the build workflow itself has no release-publishing permission.

All fork distribution code, tests and documentation were generated with OpenAI Codex (system identification GPT-6). Original upstream/expcodes code retains its credits. Human review remains pending; no claim of owner line-by-line understanding or console testing is made.


The Windows installer and portable package open the editor in a native WebView2 window.
`GarageDevBuild.exe` is the window; `GarageEngine.exe` supplies its local editor service.
View → Open in Browser uses the same service, saves, presets and model location. `Start in browser.cmd` starts browser mode when the native app is closed.
The window binds only to this computer, authenticates to its own child service, checks pending edits before quitting, and preserves existing destination files when an export fails.
Setup installs Microsoft's shared Evergreen WebView2 Runtime only when needed. The SDK version and checksum are pinned in `build_windows_native.py`; SDK notices and the signed Microsoft runtime bootstrapper ship with the Windows package.
The fork's own executables have no trusted Windows publisher certificate. They are unofficial development builds, not checked or supported by NotHGM.

### Export save file

The Edit overview, bottom bar and Send back page offer a decrypted copy of the selected slot. Use the existing console, encryption or packaging buttons for platform-ready files. Export is optional. Saving edits and sending them back works without exporting.

The development workflow runs `python fork/desktop/export-gui.py` against a temporary synthetic two-slot download with Chrome on each build runner. It checks filenames and bytes, switching slots, pending edits, rejected and successful saves, reimport, small screens and preview isolation. The test substitutes console services and packaging, and does not send anything to a console.
