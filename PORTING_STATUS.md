# Porting status — H3VR2 Save Editor v1.4

## Original APK recovery — complete

- [x] Downloaded the original v1.4 APK from the pinned HTTPS release URL.
- [x] Verified the APK SHA-256 against the known original.
- [x] Extracted 24 Python 3.14 bytecode modules from `assets/private.tar`.
- [x] Generated 24 decompiler source files.
- [x] Preserved recovered source, original bytecode, disassembly, and reports under `recovered/v1.4/`.

## Recovery findings

The original application is a Kivy-based save editor. The recovered modules cover Economy/Experience, VendOS unlocks, Inventory, Flags, operation loadouts, save scanning, backups, and save-to-device flows.

Several recovered modules contain decompiler-incomplete or suspicious code. Two catalog expressions and the inventory add-item return/error paths have been repaired and tested. A further audit found a critical defect in `Profile.write`: the temporary staging directory was removed before the staged files were passed to `os.replace`, so any dirty profile write would fail.

That staging lifetime defect is now repaired. The staged files remain available until replacements finish, and cleanup occurs afterward. Regression tests cover the write/read round trip and preservation of unknown envelope fields.

## Android runtime and packaging findings

Inspection of the original APK confirms a Kivy/python-for-android launcher, Python 3.14 runtime, SDL2 libraries, and a top-level `main.pyc` entry point. The Android replacement must preserve that runtime rather than use the incomplete PySide6-oriented recovered `h3vr2save/app.py`. See `docs/android-packaging.md` for the verified evidence and remaining packaging unknowns.

## Latest source audit

Save-source selection now uses only locations that completed a successful pull in the current scan. A failed Shizuku or SAF sync can no longer cause the editor to silently pick an old cached profile from a previous session. Direct Quest storage and the user-selected fallback folder remain available when present.

The backup-restore action now delegates to the guarded restore service instead of deleting the selected profile folder before copying. The service verifies backup checksums, creates a backup of the current profile, checks run state, and uses a staged directory replacement with rollback. Restores from SAF/Shizuku caches are then synced back through the selected transport, with failures reported explicitly.

The Quest Storage Access Framework (SAF) route is now connected to the Kivy UI through a dedicated folder-picker action. Imported profile cache slots are replaced atomically after each pull, preventing stale save files from lingering when the game removes or renames a save. Successful edits to SAF-cached profiles are pushed back through the selected document tree; a failed push is surfaced as a warning rather than reported as a completed device save.

A full Python 3.14 compile check has been added to CI for every recovered module. The first compile pass is expected to expose syntax damage that the focused logic tests do not import (including the original Kivy entry point and service module); those findings will be repaired before packaging.

## Quest APK packaging path

A reproducible packaging script and manual GitHub Actions workflow now target the original APK instead of trying to recreate its native Kivy/python-for-Android runtime from scratch. The workflow verifies the pinned original APK SHA-256, compiles all reviewed Python 3.14 modules into the embedded private archive, preserves the original Android manifest and arm64 native libraries, then zipaligns and debug-signs the result. The generated artifact still requires a Quest 3 install test. Because it is signed with a generated debug key, it cannot update an existing install signed by the original publisher; retain the original APK as rollback.

## Latest validation

The packaged APK now passes a headless startup smoke test that imports 16 modules from the actual compiled private archive, including the top-level Kivy entry point, and loads the bundled catalog (game version 20261203O: 751 items and 23 flags). The regression suite now has 42 passing tests, including inventory/store round-tripping, malformed-grid rejection, dynamic profile discovery, Shizuku staged profile replacement, and write rollback. SAF now handles direct profile-folder selection, persists URI state atomically, verifies every written file, removes obsolete save documents after verified writes, and reports asynchronous picker errors. Shizuku writes now stage the complete Profile<N>/footlong.base tree, refuse to overwrite orphan recovery folders, and refuse to sync while H3VR2 is running.

## Remaining work

- [x] Repaired the headset process-list fallback used when Android does not provide `pidof`; tests now cover both PID and process-list detection.
- [x] Reconstructed backup-manifest validation from original bytecode, including strict profile/checksum types and metadata filtering.
- [x] Reconstructed the platform-tools download/extract flow from bytecode, restoring download-before-open ordering and archive path-traversal validation.
- [ ] Reconstruct and test remaining incomplete functions, especially ADB transfer and device-only startup behavior.
- [x] Rebuild the dynamic profile selector so every existing Profile<N> slot is discovered and displayed.
- [x] Correct SAF profile identity when the user selects SaveData, an individual Profile<N>, or its footlong.base folder.
- [x] Verify SAF writes by reading every file back, and remove obsolete .json.gz documents only after all new files verify.
- [x] Stage whole-profile Shizuku replacement, preserve the footlong.base directory structure, detect a running game, and refuse to overwrite orphan recovery folders.
- [x] Reject invalid/overlapping inventory geometry and skip intentionally unopened storage pages.
- [x] Report failed profile-write rollback instead of silently swallowing rollback errors.
- [x] Add host-shell integration tests for Shizuku staging, active-game refusal, orphan protection, and full profile replacement.
- [x] Wire the Android SAF folder picker into the main Kivy screen and route profile pulls/saves through its cache.
- [x] Make SAF cache refresh atomic and reject unsafe slot/file names; add regression tests for stale-file removal and traversal rejection.
- [ ] Restore the complete original Kivy UI and save-management behavior in editable source.
- [x] Replace destructive UI backup restore with checksum-verified, guarded restore and pre-restore backup; add regression tests for successful restore and tampered-backup rejection.
- [x] Restrict profile selection to save sources successfully scanned in the current session, preventing stale Shizuku/SAF cache selection; add regression tests.
- [x] Added folder-save integration tests proving a successful edit creates a pre-edit backup, preserves unknown fields, and refuses writes during an active facility run.
- [x] Add synthetic-profile integration coverage for inventory placement and store-price edits, including save round-trip and pre-edit backup verification.
- [ ] Verify inventory placement, store/economy editing, and other mutations against a copied real Quest save fixture.
- [x] Confirm the Android launcher/entrypoint and packaging configuration; packaged Kivy entry point passes a 16-module import smoke test.
- [x] Run the reproducible APK packaging workflow and inspect its manifest, permissions, signature, and artifact.
- [x] Build an arm64 APK artifact using the original Kivy/Python 3.14 runtime.
- [x] Build an arm64 Android APK (CI artifact produced; not yet Quest-tested).
- [ ] Install and test on Quest 3 using a copied save.

**A rebuilt APK artifact has been produced, but it has not been installed or tested on Quest 3.** Latest CI run #7 succeeded after the startup smoke test and SAF cache cleanup; artifact `H3VR2-SaveEditor-v1.4-Quest3` is 38,137,190 bytes (SHA-256 `6d37a53cb73a8efbf1de17e94511ef5ece55bcc865fc485b49a7c9e1a8093f8e`). The suite reports 42 passed and the packaged archive imports 16 modules, including `main`; the catalog smoke check loads 751 items and 23 flags. Latest successful build run #36 (`50447736864`) produced the debug-signed artifact `H3VR2-SaveEditor-v1.4-Quest3` (artifact archive SHA-256 `fc01d6b4eb8de7563eec7722ce627e5225c30cb9e08fe29fc2077a52a9d946ed`). Static inspection confirms package `org.footlong.h3vr2saveeditor`, min SDK 24, target SDK 34, arm64-v8a support, Kivy `PythonActivity` launcher, landscape orientation, MANAGE_EXTERNAL_STORAGE, and Shizuku permission. It is debug-signed with a generated key, so it cannot update an install signed by the original publisher; keep the original APK for rollback. Quest 3 installation and copied-save testing remain outstanding.
