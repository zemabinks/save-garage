# Car Editor Studio contribution

Car Editor Studio is adapted from [expcodes/save-garage](https://github.com/expcodes/save-garage), release [v1.56.0-mymods.3](https://github.com/expcodes/save-garage/releases/tag/v1.56.0-mymods.3), source commit `2740dc02304e77296f329c8640db0dd16d676741`. It remains credited to expcodes under GPL-3.0 with the upstream NOTICE. Save Garage remains NotHGM’s project. This branch is a focused integration for development and upstream review; no independent release or installer is published.

Garage has a separate **Car Editor Studio** tab alongside **Mod shop** and **Merge Cars**. It provides the full-screen studio, local high-quality models, parts and rim lists, paint, fitment (including rim offset), borrowed handling, presets and share codes. The existing editor’s pending edits and save writers remain authoritative. Enable Experimental for experimental customization. Original save validation, supported callable vehicle classes and recovery/reopening rules are preserved. Character tools and hot reload from the source fork are outside this contribution.

## Optional models

The **3D models** button is available before connecting, signing in, pairing or selecting a save. Initial setup offers **Download and install models** or import of an existing local zip/folder. Declining setup keeps the app usable; setup remains available from the header and studio. Closing the progress dialog lets setup continue and refreshes the studio when it finishes. Rendering keeps Save Garage’s remembered Simple / Normal / High choice and crash recovery; the model pack never silently selects High. The built workshop room is scoped to Studio, and its load keeps unsaved edits through the existing 3D recovery guard.

The installer downloads only `mm-hq.zip` from the linked release: 2,070,175,919 bytes (1.93 GiB), SHA-256 `2754ea9ad9a89999b2c5b0ca96c5056a0071ee8f74b10e9aa05b315852383bf9`. It verifies length and digest before importing, reports progress, supports cancellation and reuses a verified cached archive. No application installer is downloaded or run. The archive expands to about 3.63 GiB; allow space for both the cache and extracted files.

Downloads use Save Garage’s existing system-curl transport, including the configured proxy. On Windows this selects the `curl.exe` supplied by Windows in System32 and uses the system certificate store. Certificate verification and HTTPS-only redirects remain enabled. Temporary connection/server failures are retried up to twice; certificate, storage and other setup failures receive specific messages. The dialog also links directly to the zip for browser download and local import if the network blocks in-app downloads. A failed transfer never imports an unchecked archive or changes a save.

Models and generated indexes live under the app’s ignored `data/car-editor/mm-hq` folder (or the configured runtime data folder); the reusable archive is in `data/car-editor/cache`. They stay off GitHub. Artwork and game models retain their owners’ rights and are not represented as GPL source. Importing accepts only flat model/metadata/texture names, bounds archive and metadata sizes, publishes complete files atomically, rejects paths escaping runtime storage and requires a loopback client for setup actions. It never writes a save.

## Validation and limits

Automated tests cover download integrity, cache reuse, damaged imports, traversal, cancellation, disk space, endpoint restrictions and existing merge/mod behavior. Browser and full compatibility results belong in the development record and CI for the exact integrated commit.

**Not tested on a console by this fork.** Fitment and handling remain experimental. The source author reports limited console observations and discrepancies between the fitment preview and in-game front/rear or extreme settings. These are not new verified console results. Use the existing backup/recovery workflow and a disposable test save for physical testing. Human review and final upstream submission approval remain pending.

The imported studio/viewer/importer are by expcodes. Integration changes, model setup, tests and this documentation were generated with OpenAI Codex (system identification GPT-6); the exact deployed revision is not exposed. Do not claim human line-by-line review or console success on the basis of automated checks.
