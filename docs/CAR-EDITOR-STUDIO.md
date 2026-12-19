# Car Editor Studio contribution

Save Garage 1.59.1 includes the Car Editor Studio by expcodes. This fork adds the managed model download, bulk plates for parked vehicles and preset storage in app data. [Official release](https://github.com/NotHGM/save-garage/releases/tag/v1.59.1) · [Studio contribution](https://github.com/NotHGM/save-garage/pull/329) · [Credits](../CREDITS.md).

Open **Edit → Garage → Car Editor Studio** to use the official Studio. Its **Use high-quality models** control selects the model set. The built-in example opens the same editor with synthetic save data.

## Optional models

The **3D models** button opens setup before connecting or selecting a save, or from the Studio. It offers the pinned download and manual import from disk. Closing the progress dialog lets setup continue. Finishing an installation refreshes the Studio’s model and search indexes.

Choose **Download models** or **Update models**, then select a source.

- **MEGA.nz** often downloads faster. It opens in your browser. After the ZIP finishes, choose **Import models → Choose ZIP**, select the file and confirm **Import this ZIP**. For extracted models use **Choose folder**. On Windows and Mac, a system dialog opens. The path field and folder list also work when the system picker is unavailable.
- **Ra1nbox** downloads and installs in the app. It supports resume and verifies the archive. **Direct ZIP** also opens a browser download.

With the current pack installed, **Check and repair** verifies and reuses the library. **Download ZIP** lets you get another copy from either source without changing the library.

The Ra1nbox folder chooser opens at the current library or a pending installation that can resume. Review the space estimate and choose **Install here**. Cancelling leaves the download idle. Setup checks write access and free space at the confirmed destination before downloading. The 3.35 GiB ZIP expands to 5.96 GiB. A fresh installation needs 9.56 GiB free, including 256 MiB of working space. The estimate accounts for a cached archive or a valid partial download.

This build uses one updated ZIP for both the automatic Ra1nbox download and manual MEGA import. Older builds keep their original Ra1nbox link. The installer checks all 3,600,454,858 bytes against SHA-256 `ad5e2df630333317a8cc7a93b8e42709aba1eb371f0cce2b2e9c46029c9e23e7`. The library covers 184 cars and 13,553 payload files, including 11,069 GLBs, 469 PNGs, 705 WebPs and 1,310 JSON files. The app builds its car and search indexes from these files and the supplied factory paint and colour data. A verified full installation replaces the selected library. Assets removed from the pack disappear after verification and publication. Choose another destination to keep both libraries. The previous library remains active during an upgrade to another drive, including after a cancelled or failed attempt. Importing the exact ZIP from disk uses the same full replacement after SHA-256 verification. Other valid ZIPs and folders can add local models and parts to a library. Studio presets are stored in the application data folder.

System curl checks HTTPS certificates, follows HTTPS redirects and uses the configured proxy or the applicable system proxy. On Windows the app launches the System32 copy. The downloader validates byte ranges and remote validators and checkpoints received data. Temporary failures get up to three retries with backoff. **Pause setup** keeps the checkpoint through application restarts. **Discard partial download** removes it. A verified cached archive can repair missing or damaged models offline. Imports build and verify a separate directory before replacing the active installation. Startup recovers an interrupted directory swap.

The default library is `car-editor` in the app data folder. A custom destination stores the library in a `Garage Studio Models` subfolder. Its `cache` directory holds the reusable archive and its `mm-hq` directory holds the installed models. The app remembers the library across launches. Reconnect a removable drive before using its models. You can clear the cached archive separately after installation. Model assets remain off GitHub and retain their owners’ rights. Setup mutations require a loopback client. The preview opens the parent’s model-only dialog and keeps its save, transfer and export restrictions.

### Troubleshooting

Rainbox must be online with its model drive connected. If it is unavailable, you can retry later or download the ZIP in your browser and choose **Import models**. The app rejects HTML error pages and verifies the full archive before installation. Builds released with the previous model checksum require this updated installer to download the new pack. Their existing installed libraries remain usable.

Open **3D models** again to see the current stage, storage requirements or saved download. If an error appears, choose **Copy diagnostic information** to share the build, platform, transport, HTTP code and last stage. A certificate error can indicate a system trust, clock or network issue. A proxy or DNS error identifies the failed connection step. Storage errors distinguish available space from write permissions. The exact cause on an affected computer requires its diagnostic report. On an older build, close it, replace the application with the corrected build for your platform and reopen the same data profile. The dialog also accepts an existing model zip or folder when the network requires a browser download.

## Storage and presets

Choose **Download models → Ra1nbox** to open the destination chooser. It starts at the current library and shows the destination and free space before **Install here**. A custom destination uses a **Garage Studio Models** subfolder. Reconnect removable storage to use its models again. **Storage and credits → Remove cached ZIP** frees the compressed archive while keeping installed models. A different destination starts a separate library; existing libraries stay on their drives.

Both Studio views keep named presets in the app data folder, preserving their distinct HQ (SGT) and standard (SGP) formats. Opening Presets imports older presets from that browser. Open the same development build in each browser that has presets to migrate. Share codes work across installations. Leaving Editor Preview discards changes to the example vehicle. Explicitly saved named presets remain available.

## Validation and limits

Automated tests cover download integrity, cache reuse, damaged imports, traversal, cancellation, disk space, endpoint restrictions and existing merge/mod behavior. Browser and full compatibility results belong in the development record and CI for the exact integrated commit.

Fitment and handling remain experimental. The Studio author reports differences between the preview and in-game front/rear or extreme settings. This fork has no physical-console verification for these changes. Use the existing backup and recovery workflow with a disposable test save when checking them on a console.

The official release includes the Studio, viewer and importer contributions by expcodes. Integration changes, model setup, tests and this documentation were generated with OpenAI Codex (system identification GPT-6).
