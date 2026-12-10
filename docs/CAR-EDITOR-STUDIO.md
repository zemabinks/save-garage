# Car Editor Studio contribution

Car Editor Studio is adapted from [expcodes/save-garage](https://github.com/expcodes/save-garage), release [v1.56.0-mymods.3](https://github.com/expcodes/save-garage/releases/tag/v1.56.0-mymods.3), source commit `2740dc02304e77296f329c8640db0dd16d676741`. It remains credited to expcodes under GPL-3.0 with the upstream NOTICE. Save Garage remains NotHGM’s project. This branch is a focused integration for development and upstream review; no independent release or installer is published.

Garage has a separate **Car Editor Studio** tab alongside **Mod shop** and **Merge Cars**. It provides the full-screen studio, local high-quality models, parts and rim lists, paint, fitment (including rim offset), borrowed handling, presets and share codes. The existing editor’s pending edits and save writers remain authoritative. Enable Experimental for experimental customization. Original save validation, supported callable vehicle classes and recovery/reopening rules are preserved. Character tools and hot reload from the source fork are outside this contribution.

## Optional models

The **3D models** button is available before connecting, signing in, pairing or selecting a save. Initial setup offers **Download and install models** or import of an existing local zip/folder. Declining setup keeps the app usable; setup remains available from the header and studio. Closing the progress dialog lets setup continue and refreshes the studio when it finishes. Rendering keeps Save Garage’s remembered Simple / Normal / High choice and crash recovery; the model pack never silently selects High. The built workshop room is scoped to Studio, and its load keeps unsaved edits through the existing 3D recovery guard.

Select **Download and install models** in the main window or open the same setup from the save-free editor preview. The app keeps the download in its runtime data folder and checks write access and disk space before requesting more bytes. A fresh setup needs 2,070,175,919 archive bytes, up to 3,902,073,068 expanded bytes and 256 MiB for indexes and staging overhead (about 5.82 GiB total). Free space already excludes the previous installation. The setup shows the remaining requirement. Manual imports also allow for any files kept from an earlier import.

The only download is `mm-hq.zip` from expcodes’ linked release, SHA-256 `2754ea9ad9a89999b2c5b0ca96c5056a0071ee8f74b10e9aa05b315852383bf9`. Its 3,954 payload files include 2,053 GLBs, 627 WebP textures and 1,274 JSON files. A separate seed index supplies 181 factory paint entries and 213 named colours. The installer generates the car, rim, fitment and handling indexes, including all six front and rear rim offsets. The other release asset, `Save-Garage-My-Mods.zip`, contains a separate application. Studio obtains everything it needs from the model zip and this contribution’s own code.

System curl checks HTTPS certificates, follows HTTPS redirects and uses the configured proxy or the applicable system proxy. On Windows the app launches the System32 copy. The downloader validates byte ranges and remote validators, checkpoints received data and verifies both the pinned size and full SHA-256 before extraction. A healthy transfer uses one release redirect. After an interruption or a server-limited range, the app requests a fresh redirect and resumes from validated bytes. Temporary failures get up to three retries with backoff. The app respects provider cooldowns and probes IPv4 after connection failures. **Pause setup** keeps the checkpoint through application restarts. **Discard partial download** explicitly removes it. A verified cached archive can repair missing or damaged models offline. Imports build and verify a separate directory before replacing the active installation. Startup recovers an interrupted directory swap.

The reusable archive is under `car-editor/cache` and active models are under `car-editor/mm-hq` in the app’s runtime data. Updates preserve this folder, saves and settings. Model assets remain off GitHub and retain their owners’ rights. Setup mutations require a loopback client. The preview opens the parent’s model-only dialog and keeps its save, transfer and export restrictions.

### Troubleshooting

Open **3D models** again to see the current stage, storage requirements or saved download. If an error appears, choose **Copy diagnostic information** to share the build, platform, transport, HTTP code and last stage. A certificate error can indicate a system trust, clock or network issue. A proxy or DNS error identifies the failed connection step. Storage errors distinguish available space from write permissions. The exact cause on an affected computer requires its diagnostic report. On an older build, close it, replace the application with the corrected build for your platform and reopen the same data profile. The dialog also accepts an existing model zip or folder when the network requires a browser download.

## Storage and presets

Choose **Download and install models** to open the folder chooser. It starts at the current library and shows the destination and free space before **Install here**. A custom destination uses a **Garage Studio Models** subfolder. Reconnect removable storage to use its models again. **Remove cached zip** frees the compressed archive while keeping installed models. A different destination starts a separate library; existing libraries stay on their drives.

Studio keeps named presets in the app data folder. Opening Presets imports older presets from that browser. Open the same development build in each browser that has presets to migrate. Share codes work across installations. Leaving Editor Preview discards changes to the example vehicle. Explicitly saved named presets remain available.

## Validation and limits

Automated tests cover download integrity, cache reuse, damaged imports, traversal, cancellation, disk space, endpoint restrictions and existing merge/mod behavior. Browser and full compatibility results belong in the development record and CI for the exact integrated commit.

**Not tested on a console by this fork.** Fitment and handling remain experimental. The source author reports limited console observations and discrepancies between the fitment preview and in-game front/rear or extreme settings. These are not new verified console results. Use the existing backup/recovery workflow and a disposable test save for physical testing. Human review and final upstream submission approval remain pending.

The imported studio/viewer/importer are by expcodes. Integration changes, model setup, tests and this documentation were generated with OpenAI Codex (system identification GPT-6); the exact deployed revision is not exposed. Do not claim human line-by-line review or console success on the basis of automated checks.
