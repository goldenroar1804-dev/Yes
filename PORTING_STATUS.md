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

The packaged APK now passes a headless startup smoke test that imports 16 modules from the actual compiled private archive, including the top-level Kivy entry point. The regression suite now has 28 passing tests, including inventory/store round-tripping and SAF cache-pruning checks. SAF sync now removes cached Profile<N> folders that disappeared from the latest complete scan and only persists a URI when Android grants both read and write access.

## Remaining work

- [x] Repaired the headset process-list fallback used when Android does not provide `pidof`; tests now cover both PID and process-list detection.
- [x] Reconstructed backup-manifest validation from original bytecode, including strict profile/checksum types and metadata filtering.
- [x] Reconstructed the platform-tools download/extract flow from bytecode, restoring download-before-open ordering and archive path-traversal validation.
- [ ] Reconstruct and test remaining incomplete functions, especially ADB transfer and app startup.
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

**A rebuilt APK artifact has been produced, but it has not been installed or tested on Quest 3.** Latest CI run #7 succeeded after the startup smoke test and SAF cache cleanup; artifact `H3VR2-SaveEditor-v1.4-Quest3` is 38,137,190 bytes (SHA-256 `6d37a53cb73a8efbf1de17e94511ef5ece55bcc865fc485b49a7c9e1a8093f8e`). The suite reports 28 passed and the packaged archive imports 16 modules, including `main`. Static inspection confirms package `org.footlong.h3vr2saveeditor`, min SDK 24, target SDK 34, arm64-v8a support, Kivy `PythonActivity` launcher, landscape orientation, MANAGE_EXTERNAL_STORAGE, and Shizuku permission. It is debug-signed with a generated key, so it cannot update an install signed by the original publisher; keep the original APK for rollback. Quest 3 installation and copied-save testing remain outstanding.
