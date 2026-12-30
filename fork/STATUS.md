# Development checkpoint

## 1.70.0-dev.1 · Wardrobe, Garage and transfers

This update combines the changes since 1.69.1-dev.2 with HGM 1.70.0 and subsequent main changes through 4113549e.

### Garage and Car Editor Studio

In **Merge**, choose **Sandking XT** and look under **Exhaust flames** for **Coal Roll**. Save Garage uses a vehicle’s own effect slot where available. On a Chavos XS, Penumbra or Rebla GTS, the part survives a local save and reopen without a matching purchase slot. The game still needs to confirm whether those cars emit smoke. Existing stacked parts and unrelated purchases survive a merge.

Resetting a car in HQ and using **Undo** restores the pending parts and previews. Choosing **None** for a borrowed rear light tint also works after reopening a draft. Model-specific rim previews and search results use the receiving car. When you undo a paint change on a plain rim, its original colour and shine return. Keep the existing MM-HQ download. Importing a model with a broken GLB header now stops before it can replace your working library.

**Paint → Livery** lists compatible factory colours and patterns first. The factory option keeps the original purchase records. A shop option can add a purchase. Paint shows one finish picker. Studio also corrects side and rear neon colours on affected libraries and applies shared rim sizes before separate axle settings. Thanks to lameche33 for the Carbonizzare case and the French translation improvements.

**Duplicate** can add a copy again after **Undo**. A delayed response cannot add a copy to a newly opened save.

In both designs, you can fold **Review** or **Copy** to make room for the editor. Open it again and your selected destination is still checked.

### HGM updates

Try **Map → Map builder** in Editor Preview, or open **Season and colours** to select a chapter’s weather cycle. Wardrobe adds Police clothing and the option to borrow only a character’s hair. Race medals and wins can be edited individually. The release includes the Moses vehicle job fixes and PS5 backup and restore controls.

### Outfit Editor

With enlarged text, the studio makes space for **Done** and the wardrobe toolbar in both designs. Scroll below the preview for outfit actions. **Quick mode** gives that space to the catalogue. In **Editor Preview**, try an outfit code or search by character name without opening your personal outfits. **Share** opens the correct tab after importing a code.

In **Wearing**, choose a piece and change **How it’s worn**. When the model library identifies that style, the preview switches its cut or colour and keeps the camera in place. If the style can’t load, the editor tells you when it’s still showing the previous one. Older libraries can only show their usual model.

On a small screen, use the information button beside the model to see which pieces or character could not be shown. Close the message to return to the same view.

If a model file is broken or has no drawable surface, the preview keeps the working garment or falls back to the player. Select the style or look again after the file is repaired. An empty HD model leaves the standard model visible.

The tattoo warning no longer counts Cellerica Tourguard’s torso armour as ink. This changes only the warning. The saved look still includes the armour.

Search for **Downplay**, **DWNPLY** or **cs_dwnply** to find the same look for Jason and the matching clothes in **NPC swap**. If **Play as another character** uses Jason or Lucia for a missing or mixed look, the preview says who is on screen. The choices that can be saved stay the same.

In **NPC swap**, **Clothes made for a character** now checks each piece’s style before it shows **Take off**. If you have the same shoes in another style, the outfit still offers **Put it on**.

### Transfers and Studio

PS5 pairing reports a busy port and shows when sent edits have been accepted. Search Help for **NW-102254-4** for connection checks. Saved local files have a **Go to export** shortcut.

**Send back to Xbox** shows progress from connecting and backing up through upload and verification. If the Windows helper stops answering, the app explains how to recover. Reopening the window can follow an active transfer. If delivery is uncertain, check the cloud copy before sending again. Tested offline with simulated transfers. Live Xbox confirmation is still pending.

**Car Editor Studio → More** uses the part name from the open list when it can be identified. For example, the Chavos XS now shows **Full Body Graffiti**. Unknown lists keep their ID. This changes the labels only.

### First visit

New profiles start in **zema design**. Choose **Preview the editor** to try the picture menu without signing in or opening a save. **Use original layout** switches back immediately. Existing profiles keep their layout. An older installation with no choice on record gets one **Use zema design** invitation beside the preview button. You can always switch in **Colours**.

### zema navigation and vehicle previews

In zema design, open Garage and use the arrow keys to browse your cars. The photo and car details follow each selection. When you pause, the 3D preview loads if the model is available. You can also start it immediately with Turntable. In Special vehicles, use the section links to jump past long lists.

The car, outfit and equipment galleries use larger previews and clearer captions. Changing a clothing category keeps the rest of the editor in place. Short transitions follow menu changes and respect Reduce Motion. Default remains available on the same draft.

Help keeps its return button in view on short screens. Search includes French names for vehicle parts. Update controls are available in Hungarian.

## 1.69.1-dev.2 · Zema Design

This build follows 1.69.1-dev.1 on the same development update channel. Identify it by the full source commit in the build metadata. It includes the earlier 1.69.1 changes and adds a reversible Zema Design choice in Colours. Default remains available. The [visual guide](ZEMA-DESIGN.md) covers the editor, full menus and supporting screens.

Garage previews use the installed Studio models and the parked vehicle’s parts and paint. The Outfit Editor uses the wardrobe’s existing models, fitted accessories and saved looks. This build also fixes plate feedback, search and keyboard focus, retry visibility, narrow layouts and reduced motion. The existing save, transfer and update safeguards remain in effect.

In the full-screen Studio, the car and service bay share one 3D scene. The wheel and cabin views use the model’s own reference points when available. Choose Simple background for the pink Studio. If the room finishes loading while hidden, it stays hidden until selected and then aligns with the current car. Undo messages clear the part list and the category tabs.

The vehicle gallery keeps keyboard focus and the selected row in place as the model catalogue arrives. Plate previews batch their layout work during bulk edits.

The Studio turntable button follows the camera when a narrow window closes a wheel or cabin view. Returning to a loaded workshop fits the floor to the current vehicle. Pink stays available while a room loads or if the room cannot load.

The character picker keeps focus on the next action after you pick or remove a look. On small windows the shortcut row follows the measured draft bar as text wraps.

The Outfit Editor keeps the current hair and clothing when you change characters or quality during a fade. Taking off a garment while a model loads leaves it off. Putting it back uses the latest selection. Pictures, favourites and recent looks stay with the right character when both share a slot number.

Help, Credits, Discord and Service open at the beginning of the page. In the Default design, the enlarged header scrolls with the content in narrow or short windows so the Back link stays accessible.

Parked vehicle estimates appear in place as the catalogue loads. The Garage keeps the current action and keyboard focus when new vehicle art arrives and its navigation has not changed.

The Studio part paint update includes the Paint group, individual layer names and swatches, part search and shared colour shortcuts. Vehicle-specific paint labels and search aliases distinguish front lids and rear covers. Studio also lists the visible parts that use the selected paint layer when the model provides that information.

Studio now matches paint layers to the car’s panels before translating their names. The preview distinguishes a whole panel from a detail on the same mesh in all 15 translations. The shared-save search also recognises the memory.dat filename in every language.

The paint picker, panel help, save warnings and Simple background switch follow the selected language. Switch between the 3D workshop and the plain backdrop without losing the car’s position or edits.

Run the [paired checks](UI-COMPATIBILITY.md) against both the source and staged editor before distribution. Keep the private comparison archive, test profiles and model libraries outside the package.

## 1.66.0 · Studio model downloads

Both providers use the in-app installer. Keep one pinned MM-HQ ZIP and the original Ra1nbox URL available to older releases. Check both choices, cross-provider resume, checksum rejection, cache-only downloads and previous-library upgrades before release. The mirror supplies a public file ID and the decryption key stays in the client. Never record ticket URLs in checkpoints or diagnostics.

## Fork feedback · next build

Help and error cards open the fork’s public GitHub forms. Copy details uses only approved diagnostic fields.
Keep the form IDs aligned with ui/fork-feedback.js and the category headings with .github/feedback.py.
Run node fork/desktop/gui/feedback.cjs after installing its pinned test dependency. No change to saves or updates.

## Pre-release regression checks

The draft tests include Give tools. Vicki’s hair and full-look checks use the 1.64.0 native bun tint.
The Xbox checks exercise both preview and save preparation. The busy relay test measures every status request
during the free wait separately from startup probes and still limits the total number of requests.
Intel packaging runs the browser export checks on macOS 15. The hosted macOS 26 Intel browser stalled
after the first download event. Source and upgrade checks still run on 26. The export test now identifies
any download that fails to finish within the browser action timeout.

## Save Garage 1.64.0

Includes HGM’s vehicle protection and boost checks and optional colour themes. The updater retires verified older packages after a healthy restart and preserves the launcher fallback. The first five published builds after v1.63.1-dev.1 also clean up eligible historical packages.

## Save Garage 1.63.1

Includes the Vicki body correction and experimental NPC clothing controls from NotHGM. Keep the existing model library and user data. The Mac export test allows a longer overall run on busy hosts while keeping the same per-action limits and checks.

Maintain this page in place. Keep local evidence private.

## HGM 1.63.0 integration · 15 December 2026

The release includes the Body preview, Vicki changes and Vietnamese. HGM merged the independent Copy code and Studio list fixes in [#477](https://github.com/NotHGM/save-garage/pull/477) and [#478](https://github.com/NotHGM/save-garage/pull/478). Keep the upstream tests for both. Sharing eligible vehicles outside a garage remains a separate experimental feature. The fork’s extra plate, sharing and update labels also support Vietnamese.

Upgrade fixtures now follow the checked-out app version. Apple Silicon checks use the Xcode 27 runner that completed both previous release jobs. The scheduled sync has more time for the full suite. Check the release page separately for published packages.

## Model import and download choices · 15 December 2026

Windows and Mac users can choose a ZIP or folder in a system dialog. The path field and local file list also work without a native picker. New installs offer automatic installation from Ra1nbox or a MEGA download for manual import. Existing libraries keep their repair and cache controls. Run `node fork/desktop/gui/model-chooser.cjs` with the GUI test dependencies to check the choices, fallback and narrow layouts with simulated responses.

## Vehicle sharing and Studio navigation · 15 December 2026

Copy code starts the clipboard request during the click. When clipboard access fails, the code stays selected for manual copying or a retry. Share also reads eligible personal and phone-list vehicles from their saved parts records. It leaves out tracking, identities and cargo. Studio keeps the car list and keyboard focus when a model loads or fails.

The focused suite passed 195 checks and skipped four requiring optional saves. Synthetic codes round-tripped into a separate save. Chromium and Mac WebKit exercised delayed responses, denied clipboard access and scrolling with simulated model loads. Run `node fork/desktop/gui/studio-share.cjs` after installing the existing GUI test dependencies. Sharing outside a garage still needs console testing.

## HGM 1.62.0 integration · 14 December 2026

The candidate combines HGM’s queue checks, Send back recovery, PC save safeguards, Wardrobe and Garage updates with the fork’s existing features. The isolated example supports Body sliders and local custom hash checks. Bulk plates explain why a vehicle parked through ScooterBrothers is skipped. The [1.61.0 development release](https://github.com/zemabinks/save-garage/releases/tag/v1.61.0-dev.1) remains separate from this source integration.

## HGM 1.61.0 integration · 14 December 2026

The candidate includes HGM’s Missions view, PC save support, transfer safeguards and Studio fixes. The read-only example supports Missions. The bulk plate gallery now uses the new confirmation step, exact eight-position layouts, experimental blank plates and pending donor cars. A model library without lamp colours can use the car’s Mod shop lists. Existing fork checks cover the gallery, selective undo, lamp swatches and save-free entry points. Package and release status must be verified separately.

## Save-free Edit · 13 December 2026

Packaged dev.3 kept reloading the example editor because the example reported the upstream version. The preview now reports the running build version and keeps its isolated, read-only session. In a disposable Mac profile, the original package navigated eight times in under two seconds. With the fix, both Edit and Preview the editor reached Garage once per click. Chrome and WebKit passed, including closing and reopening the preview.

All 50 preview and fork tests, JavaScript syntax checks, the Mac package smoke test and a synthetic model import passed. Package checks now compare the example state with the shipped script version and exercise both entry points. Public dev.3 assets are unchanged.

## Release signing · 13 December 2026

Use the [direct signing command](desktop/UPDATES.md#release-owner) for the next authorized release. The owner approves the version in macOS without choosing a file. The previous setup tool remains available. All 37 fork tests passed. The new helper checked copies of the four dev.3 archives without requesting the real key. An isolated Swift key exercised signing and refusal of changed inputs. Live approval with this companion awaits the next authorized release.

## Unified plates · 13 December 2026

[def28dd2](https://github.com/zemabinks/save-garage/commit/def28dd282944996251fbc262bc7b0d2decce1cd) unifies [bulk plates](README.md#change-plates-on-many-cars) on top of a2ce16f0. Live text works on 87 of 94 designs. Seven dealer graphics remain artwork only. Twenty byte-level cases passed, including every split length. The browser saved two of three vehicles, preserving the unchecked car and the original file. Chrome and Mac WebKit exercised the gallery.

[Source and package checks](https://github.com/zemabinks/save-garage/actions/runs/49143237626) passed on Windows, Linux and Intel Mac. Linux passed on retry after a timing-sensitive send-back simulation. GitHub cancelled the queued Apple Silicon job due to runner capacity. The [alternate ARM64 job](https://github.com/zemabinks/save-garage/actions/runs/49156782050) checked out the identical source and passed the browser, packaging and local import checks. The QA workflow remains separate. Live model downloads and updater upgrade trials were outside this change. [Physical PS5 verification](PS5-PRO-TEST.md) remains open.

## Verified · 13 December 2026

[7ab33971](https://github.com/zemabinks/save-garage/commit/7ab339711c1132e96cf26e7c9aaff1e9a75509c7) adds consent-based, signed development updates to the existing dialog. [Checks and packages](https://github.com/zemabinks/save-garage/actions/runs/49126974521) passed the Linux, Windows and Intel Mac suites, JavaScript checks and native builds. All four targets passed packaged upgrades, reopening and recovery after a failed first launch with temporary test keys. The Apple Silicon upgrade job needed a retry after a disk image resource error and a runner shortage. The backup retry simulation now uses two explicit busy replies. Its independent test change is 0653e187.

[Windows](https://github.com/zemabinks/save-garage/actions/runs/49132191803) passed installed and portable encryption and decryption in the browser and desktop window with a simulated service. [Both Mac disk images](https://github.com/zemabinks/save-garage/actions/runs/49131891902) matched their respective ZIPs. On one Intel Mac, four warm starts to first state took 892 ms median on dev.2 and 1,079 ms on the candidate. Keep rollback protection when investigating startup cost.

## Published · 13 December 2026

[1.60.1-dev.3](https://github.com/zemabinks/save-garage/releases/tag/v1.60.1-dev.3) is public as an unofficial prerelease at [def28dd2](https://github.com/zemabinks/save-garage/commit/def28dd282944996251fbc262bc7b0d2decce1cd). The download table covers Windows x64, Intel Mac, Apple Silicon Mac and Linux x64. Users of dev.2 and earlier need one manual install. The published update manifest and signature passed verification for all four targets. Follow the [owner procedure](desktop/UPDATES.md) for future releases. Keep the dev.1 recovery point.

The [Windows check](https://github.com/zemabinks/save-garage/actions/runs/49159457509) passed encryption and decryption with a simulated service in both app and browser modes for the installer and portable ZIP. [Both Mac disk images](https://github.com/zemabinks/save-garage/actions/runs/49159719575) matched the release ZIPs. No real console transfer, live GarlicSaves job or fresh model pack download was part of this verification.

Keep [PR #391](https://github.com/NotHGM/save-garage/pull/391) independent. Clean main matches upstream 4232e85d. Live console transfers, Xbox and the [PS5 Pro check](PS5-PRO-TEST.md) remain unverified.
