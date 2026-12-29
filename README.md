# Garage Development Build

**[Download v1.69.1-dev.2][release]** · [Install MM-HQ](#mm-hq-models) · [Update the app](#updates) · [Get help](#support-and-feedback)

This free, open-source editor lets you edit GTA VI story saves on your computer. Try parts and paint in Car Editor Studio or put outfits together for Lucia and Jason. Choose **Preview the editor** to explore the editor without a save or sign-in.

This is **[zema](https://github.com/zemabinks)’s unofficial, modified fork** of Save Garage 1.69.1. NotHGM maintains the original project and does not make, check or support these builds.

Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)

## Downloads

| Platform | Desktop app | Web browser |
| --- | --- | --- |
| **Windows x64** | [Installer][win-setup] · [Portable ZIP][win-zip] | Extract the [ZIP][win-zip] and open `Start in browser.cmd`. |
| **Intel Mac** | [DMG][intel-dmg] · [ZIP][intel-zip] | Open the app and choose **View → Open in Browser**. |
| **Apple Silicon Mac** | [ARM64 DMG][arm-dmg] · [ZIP][arm-zip] | Open the app and choose **View → Open in Browser**. |
| **Linux x64** | Browser only | Extract the [tar.gz][linux] and run `GarageDevBuild`. |

On a Mac, check **Apple menu → About This Mac**. An Apple M-series chip uses Apple Silicon.

- **Windows** — Run the installer or extract the portable ZIP into a fresh folder and open `GarageDevBuild.exe`. To open your current session in a browser, choose **View → Open in Browser**.
- **Mac** — Open the DMG and drag **Garage Development Build** into Applications. Launch it from there.
- **Browser mode** — Keep the app, launcher or command window open while you work.

The fork uses a separate `GarageDevBuild` data folder. Keep your existing saves, backups and model library when upgrading. Windows builds have no publisher certificate. The Mac app is ad hoc signed and has no Apple notarization.

[Release notes][release] · [Matching source][source] · [Build information][build-info] · [SHA-256 checksums][hashes] · [All releases](https://github.com/zemabinks/save-garage/releases)

## MM-HQ models

**MM-HQ adds high-quality 3D models for 184 vehicles.** The library is optional. Both download sources provide the same verified ZIP. You can reuse your existing library.

1. Open **3D models → Download models**. You can do this before opening a save.
2. Choose **MEGA.nz** or **Ra1nbox**. Both download inside the app. Choose a folder, check the space estimate and select **Install here**.
3. Go to **Edit → Garage → Car Editor Studio** and turn on **Use high-quality models**. Search by vehicle name, class or ID to check HQ availability.

Allow about **10 GiB free** for a fresh installation. The ZIP is 3.35 GiB and the extracted files take another 5.96 GiB. Keep an external model drive connected while using it.

| If you… | Do this |
| --- | --- |
| Already have the files | Open **3D models → Import models** and select **Choose ZIP** or **Choose folder**. |
| Hit a MEGA limit or lose the connection | Choose **Resume download**, select either source and reuse the same folder. Studio verifies the partial download first. |
| See missing models | Reconnect the library drive and choose **Check and repair**. Vehicles outside the HQ library can still use the standard editor. |
| Need space after installation | Choose **Storage and credits → Remove cached ZIP** to keep the extracted models. |

[Model setup, storage and troubleshooting][models]

## What’s new in 1.69.1-dev.2

- **zema design** adds a picture menu and a split editor. Use **Colours** to turn it on or return to the original layout.
- **Switch saves** from the zema home screen. Choose **Download** to return to the console transfer screen or **Open another save** to see earlier PS5 downloads. If you opened a standalone file, use **Close the file** first.
- **Garage** keeps your selection and keyboard focus while the vehicle list loads. Studio adds a workshop view and a simple background.
- **Studio → Paint** shows individual paint layers, swatches and searchable part names. On supported models you can see which panels share a colour before changing it.
- **Outfit Editor** keeps your latest choices when you switch characters or quality while models are loading.

This update includes Save Garage 1.69.1 with driven-wheel selection, easier outfit browsing and the fix for saving outfits with a body code.

### Car Editor Studio

- **Body Paint** lets you set the base colour, finish and reflected highlight independently across five layers. Choose **Keep current highlight** to change the base alone. Studio shows which layers the model uses.
- **Try Purple Met** under **Paint → Secondary · Purple Met**. Rotate the car to see where the secondary material catches light. The pairing preserves your finish. The preview approximates reflections, and an in-game gradient remains unconfirmed.
- **Vehicle options** include standard parts alongside HQ choices. Look under **Wheels** for **Rim lights** and **Rear rim lights** on supported vehicles. Studio does not show rim lighting in 3D. Its in-game appearance remains unverified.
- **Garage tools** include **Change plates on many cars**, vehicle presets and fuel and dirt controls where the save records those values.

> [!IMPORTANT]
> The showroom colour picker is preview only. Check the editor’s save and Experimental labels before applying a change. Keep a separate backup before testing experimental edits.

### Wardrobe, creations and backups

- Search the NPC clothing gallery, combine multiple pieces and choose the exact version when several items share a code. The 1.68 update expands support for clothing, tattoos, piercings and accessories.
- Store vehicle and character creations locally, organise them and review imports before applying them. Leaving Preview discards changes to the example save. Named Studio presets you explicitly save are kept.
- Use **Keep a copy** on a local save to preserve a checkpoint without replacing the open file. This build also includes the 1.67 readability and controller navigation changes.

<details>
<summary>See Car Editor Studio and Wardrobe in action</summary>

| Car Editor Studio | Wardrobe |
| --- | --- |
| ![Trying paint, rims and body parts in Studio](assets/screens/garage-car-editor-studio.gif) | ![Trying outfit pieces in the 3D wardrobe](assets/screens/wardrobe-3d-outfit-editor.gif) |

These examples come from the original Save Garage project. Available controls depend on the vehicle, model library and save.

</details>

## Updates

Open the version button in the main window to see the running build. **Check automatically** looks for a newer build at startup and every six hours. **Check for updates** runs a check now. If the switch gives a read-only error in Editor Preview, choose **Leave preview** and change it in the main window.

- **Windows x64, Intel Mac, Apple Silicon Mac and Linux x64** have signed in-app updates for this release. Choose **Download and install**, finish your edits and transfers, then choose **Restart**. The app verifies the package for your platform.
- **On 1.60.1-dev.2 or earlier?** Install a current build from [Downloads](#downloads) manually. Those older versions cannot verify this fork’s update key.

[Signed update list][index] · [Signature][signature] · [How updates work][updates]

## Using a save

Keep an untouched backup. Start with a spare manual save and check the result in game before replacing anything you need.

- **PS5** — Put your computer and PS5 on the same local network. Choose **Find my PS5**, sign in to GarlicSaves and follow the pairing and Data Transfer prompts. Download a save, edit it and review the changes before sending it back. The normal PS5 workflow sends save data and your PSN account ID to GarlicSaves for processing. [Transfer guide][transfer] · [Data and privacy][privacy]
- **Local file** — Choose **Open a save file** to edit a copy of a supported local save. Review the export destination before replacing a file.
- **Xbox Series X|S** — Cloud transfer requires Windows and the Xbox app. Read the in-app account and cloud sync warnings before continuing. [Platform guide][platforms]

<details>
<summary>Player test notes and experimental features</summary>

These notes preserve the original project’s player reports. They do not certify every change in this fork.

- **Back to an Xbox (Windows, tested by players):** saving back to an Xbox works on Windows. Tested on
  Xbox by players, not by us: LotteWS on an Xbox Series X ([#120](https://github.com/NotHGM/save-garage/pull/120)), NeoK182, jays8043 and others. On **Connect**,
  choose **Xbox Series X|S**; sign in through the Xbox app on this PC with the account you play GTA VI on. Choose **Check Xbox account**, then **Use this account**. Review the correct slot before **Send to Xbox**.

| Area | Notes from the original project |
| --- | --- |
| **Garage** | The **Police & emergency** tab includes 3D previews where models are available. You can add the Enforcer Coquette, the Valiant Tempesta and the Alpha Bison (research by someasshole). The Enforcer Coquette tested on a PS5 by someasshole was built using TwistIt’s method. |
| **Completion** | Shooting range medals were tested on a PS5 by sauronshotdogs and .88888: the map shows gold. Player .88888 saw gold medal icons on every course on the map on a PS5. For rewards, start a challenge at each range and quit it or fail it, but don't finish it (a finished run below gold sets the medal back down): each range's rewards unlock after that, one range at a time. |
| **Missed events** | If you missed **No Paws Clause**, the editor can re-offer it (experimental, not tested on a PS5 yet). An earlier attempt left the encounter marked as finished. 1.52.0's re-offer clears that too; it needs a PS5 test. |

</details>

For detailed game mechanics, see the original 1.69.1 guides to [editing][edits], [vehicles][vehicles], [transfers][network] and [troubleshooting][help]. Use the fork downloads and update instructions above for Garage Development Build.

## Support and feedback

[Search existing issues](https://github.com/zemabinks/save-garage/issues) or [choose a form](https://github.com/zemabinks/save-garage/issues/new/choose) for this fork.

[Report a bug](https://github.com/zemabinks/save-garage/issues/new?template=bug_report.yml) · [Get technical support](https://github.com/zemabinks/save-garage/issues/new?template=technical_support.yml) · [Request a feature](https://github.com/zemabinks/save-garage/issues/new?template=feature_request.yml) · [Request an update](https://github.com/zemabinks/save-garage/issues/new?template=update_request.yml)

Include your running version, operating system, desktop or browser mode and steps to reproduce the issue. For model problems, include the vehicle and whether MM-HQ was on. You can also start a report from **Help → Feedback & support**.

**Reports are public.** Review copied details and crop screenshots. Leave out saves, backups, raw logs, account IDs, paths, network addresses, keys and PINs. Follow [Security](SECURITY.md) for private concerns.

## Source and credits

Use the [1.69.1-dev.2 source tree][tree] to inspect the published build. The default development branch can differ from a release. [Fork workflow](fork/README.md) · [Contributing](CONTRIBUTING.md)

Thanks to NotHGM and the Save Garage contributors, and to expcodes for the original Car Editor Studio. [Support the original project](https://savegarage.dev/support) · [Full credits](CREDITS.md)

The code is available under [GPL-3.0](LICENSE) with the additional terms in [NOTICE](NOTICE). Game models and artwork belong to their respective owners. This fan project is independent of Rockstar Games and Take-Two Interactive.

[release]: https://github.com/zemabinks/save-garage/releases/tag/v1.69.1-dev.2
[win-setup]: https://github.com/zemabinks/save-garage/releases/download/v1.69.1-dev.2/GarageDevBuild-1.69.1-dev.2-windows-x64-setup.exe
[win-zip]: https://github.com/zemabinks/save-garage/releases/download/v1.69.1-dev.2/GarageDevBuild-1.69.1-dev.2-windows-x64.zip
[intel-dmg]: https://github.com/zemabinks/save-garage/releases/download/v1.69.1-dev.2/GarageDevBuild-1.69.1-dev.2-macos-x64.dmg
[intel-zip]: https://github.com/zemabinks/save-garage/releases/download/v1.69.1-dev.2/GarageDevBuild-1.69.1-dev.2-macos-x64.zip
[arm-dmg]: https://github.com/zemabinks/save-garage/releases/download/v1.69.1-dev.2/GarageDevBuild-1.69.1-dev.2-macos-arm64.dmg
[arm-zip]: https://github.com/zemabinks/save-garage/releases/download/v1.69.1-dev.2/GarageDevBuild-1.69.1-dev.2-macos-arm64.zip
[linux]: https://github.com/zemabinks/save-garage/releases/download/v1.69.1-dev.2/GarageDevBuild-1.69.1-dev.2-linux-x64.tar.gz
[source]: https://github.com/zemabinks/save-garage/releases/download/v1.69.1-dev.2/GarageDevBuild-1.69.1-dev.2-source.tar.gz
[build-info]: https://github.com/zemabinks/save-garage/releases/download/v1.69.1-dev.2/BUILD-INFO.json
[hashes]: https://github.com/zemabinks/save-garage/releases/download/v1.69.1-dev.2/SHA256SUMS.txt
[index]: https://github.com/zemabinks/save-garage/releases/download/v1.69.1-dev.2/GarageDevBuild-updates.json
[signature]: https://github.com/zemabinks/save-garage/releases/download/v1.69.1-dev.2/GarageDevBuild-updates.json.sig
[tree]: https://github.com/zemabinks/save-garage/tree/v1.69.1-dev.2
[models]: https://github.com/zemabinks/save-garage/blob/v1.69.1-dev.2/docs/CAR-EDITOR-STUDIO.md
[updates]: https://github.com/zemabinks/save-garage/blob/v1.69.1-dev.2/fork/desktop/UPDATES.md
[network]: https://github.com/zemabinks/save-garage/blob/v1.69.1-dev.2/docs/transfer-network.md
[transfer]: https://github.com/NotHGM/save-garage/blob/v1.69.1/README.md#how-to-use-it
[privacy]: https://github.com/NotHGM/save-garage/blob/v1.69.1/README.md#what-leaves-your-computer
[platforms]: https://github.com/NotHGM/save-garage/blob/v1.69.1/README.md#other-platforms-experimental
[edits]: https://github.com/NotHGM/save-garage/blob/v1.69.1/README.md#what-you-can-change
[vehicles]: https://github.com/NotHGM/save-garage/blob/v1.69.1/README.md#vehicles
[help]: https://github.com/NotHGM/save-garage/blob/v1.69.1/README.md#troubleshooting
