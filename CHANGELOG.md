# Changelog

## v0.1.5 — Preserve recovered source and bytecode

- Updated the recovery workflow to disassemble every recovered Python 3.14 code object.
- Added an automated source/bytecode audit report.
- Added a repository-preservation step for recovered source, original bytecode, disassembly, and reports under `recovered/v1.4/`.
- Increased recovery artifact retention to 90 days.
- Documented the inventory return-contract mismatch and other critical decompiler defects.

### Not included

- No rebuilt or modified APK.
- No Quest 3 install or live save-editing test.
- Recovered source remains under review and is not ready to ship.

## v0.2.0 — Recovered logic repair

- Repaired catalog bounds-center parsing and name/ID search.
- Reconstructed inventory add-item return values and no-room error from bytecode disassembly.
- Added regression tests and CI workflow for recovered catalog/inventory behavior.
- No APK rebuilt or released in this update.

## v0.2.1 — Repair profile write staging

- Fixed a critical recovered-source defect that deleted the temporary staging directory before attempting to replace save files.
- Kept staged compressed save files alive through the replacement phase and guaranteed cleanup afterward.
- Added regression coverage for profile write round-tripping, unknown envelope-field preservation, and clean no-op writes.
- No APK rebuilt or released in this update.

## v0.2.2 — Repair headset process detection

- Reconstructed the Android `ps -A` fallback from the original Python 3.14 bytecode.
- Corrected the decompiler-corrupted generator logic that could return a TypeError instead of a running/not-running result.
- Added regression tests for the `pidof` path and both process-list outcomes.
- No APK rebuilt or released in this update.

## v0.2.3 — Repair backup manifest validation

- Reconstructed backup-manifest validation from the original Python 3.14 bytecode.
- Rejects boolean/negative profile numbers and malformed checksum maps.
- Filters OS metadata entries and ignores manifests whose profile directory is missing.
- Added regression tests for valid manifests and invalid field types.
- No APK rebuilt or released in this update.

## v0.2.4 — Correct process-list test fixtures

- Fixed escaped newline characters in the Quest process-list regression fixtures.
- The previous run exposed a fixture-format issue; the process-detection test is being rerun against realistic multi-line output.
- No application code change or APK release.

## v0.2.5 — Repair ADB platform-tools download

- Reconstructed the original platform-tools download and install sequence from Python bytecode.
- Fixed the decompiler-corrupted ordering that attempted to open the ZIP before downloading it.
- Restored archive path-traversal checks, staged extraction, existing-install rollback, cleanup, and executable permissions.
- Added tests for successful download and malicious ZIP path rejection.
- No APK rebuilt or released in this update.

## v0.2.6 — Add full recovered-source compile validation

- Expanded CI to compile-check every recovered Python module with Python 3.14 before running regression tests.
- This catches decompiler-created syntax errors outside the currently tested catalog/inventory paths.
- No APK rebuilt or released in this update.

## v0.2.7 — Add folder-save integration coverage

- Added end-to-end tests for the original folder-save service.
- Confirms a successful edit creates a backup before writing, preserves unknown save fields, and returns a verified result.
- Confirms an active facility run blocks the save and leaves the profile and backup directory untouched.
- No APK rebuilt or released in this update.

## v0.2.8 — Document original Android runtime

- Inspected the original APK's native libraries, DEX launcher, embedded private archive, and python-for-Android environment.
- Confirmed the original Android runtime is Kivy/python-for-Android with Python 3.14 and SDL2; the top-level `main.pyc` is the launcher entry point.
- Documented the arm64-v8a target and identified the incomplete PySide6 module as unsuitable for the Android rebuild.
- No APK rebuilt or released.

## v0.2.9 — Repair Quest folder access and cache sync

- Added a dedicated Android folder-picker action to the original Kivy screen.
- Connected SAF folder pulls to profile discovery and saves back through the persisted document-tree permission.
- Replaced each cached profile atomically after a complete pull, removing stale save files without modifying the selected Quest source folder.
- Added filename/profile validation and regression tests for stale-cache removal and path traversal rejection.
- No APK rebuilt or Quest-installed in this update.

## v0.2.10 — Make backup restore safe

- Removed the UI restore path that deleted the selected profile before attempting to copy the backup.
- Routed restore through the guarded service: verify backup checksums, check run state, back up the current profile, and use staged directory replacement with rollback.
- Sync restored SAF/Shizuku cache profiles back through the selected transport and report sync failures.
- Added regression tests for restoring while preserving the previous profile and rejecting tampered backups.
- No APK rebuilt or Quest-installed in this update.

## v0.2.11 — Add reproducible Quest APK packaging

- Added a private-archive packager that compiles the recovered Python 3.14 sources into the original APK's `assets/private.tar` while preserving catalog assets and the existing Kivy/SDL2/arm64 runtime.
- Added archive path validation and stale-signature removal before APK re-signing.
- Added package-script tests for module compilation, runtime-asset preservation, and unsafe archive rejection.
- Added a manual GitHub Actions workflow that verifies the pinned original APK SHA-256, runs all regression tests, zipaligns and debug-signs the APK, verifies the signature, and uploads the Quest artifact.
- The workflow has not yet been run; no APK build or Quest test is claimed.

## v0.2.12 — Prevent stale save-source selection

- The live scan now records only save sources that were successfully accessed during the current scan.
- Profile lookup no longer falls through to stale Shizuku/SAF cache folders after a failed sync.
- Added source-selection validation and regression tests.
- No APK rebuilt or Quest-installed in this update.

## v0.2.13 — First Quest APK artifact built

- Ran the new APK packaging workflow successfully against the checksum-pinned original v1.4 APK.
- Compiled 25 reviewed Python modules into the original private archive and preserved the original PySide6 desktop helper bytecode rather than compiling its damaged decompilation.
- Preserved the original Kivy/PythonActivity launcher, Python 3.14 runtime, SDL2 libraries, and arm64-v8a native libraries.
- Zipaligned and debug-signed the resulting APK; signature verification and alignment checks passed.
- Static manifest inspection confirms package `org.footlong.h3vr2saveeditor`, min SDK 24, target SDK 34, landscape orientation, arm64-v8a support, MANAGE_EXTERNAL_STORAGE, and Shizuku API permission.
- CI run: [50446456391](https://github.com/goldenroar1804-dev/Yes/actions/runs/50446456391). Artifact SHA-256: `29217836163e66bd303354ffaa358648e5d8a10280aff67f9009cc114b442923`.
- This is a debug-signed test artifact, not a release. It has not been installed or tested on Quest 3. Keep the original APK for rollback; the debug signature will not update an original-publisher-signed installation.

## v0.2.14 — Smoke-test packaged startup and expand save integration tests

- Added a headless smoke test that extracts the APK's compiled private archive and imports 16 packaged modules, including the top-level Kivy entry point.
- Added an end-to-end synthetic profile test that adds an inventory item, changes store prices, writes the profile, and verifies both edits, unknown fields, and the pre-edit backup.
- Added validation that negative shop prices are rejected.
- Latest CI build run: [50446653514](https://github.com/goldenroar1804-dev/Yes/actions/runs/50446653514). Regression suite: 26 passed; packaged startup smoke test: 16 modules imported; APK signature/alignment and manifest checks passed.
- Latest APK artifact SHA-256: `cf7ecb586022b3812feb5fb909504407932f81954ee91cd3f2b0a0d5ed86e774`.
- Still a debug-signed test artifact; no Quest 3 install or copied real-save test yet.

## v0.2.15 — Tighten SAF permission and stale-profile handling

- Persist the actual read/write grant flags returned by Android instead of assuming both requested flags were granted.
- Require both read and write permission before accepting the selected Quest folder for editing.
- After a complete SAF sync, prune cached Profile<N> directories that are no longer present in the selected tree; failed/incomplete pulls do not prune the cache.
- Added regression tests for stale-profile removal and invalid profile names.
- No APK installed or tested on Quest.

## v0.2.16 — Rebuild after SAF cache repair

- Expanded regression suite to 28 passing tests, including inventory/store save round-tripping, backup verification, and SAF cache pruning.
- Rebuilt the APK from the original Kivy/Python 3.14 runtime; the packaged archive smoke test imported 16 modules including the Kivy entry point.
- APK alignment, signature verification, and manifest inspection passed in CI run [50446810982](https://github.com/goldenroar1804-dev/Yes/actions/runs/50446810982).
- Artifact SHA-256: `6d37a53cb73a8efbf1de17e94511ef5ece55bcc865fc485b49a7c9e1a8093f8e`.
- Still awaiting Quest 3 installation and copied-real-save testing.

## v0.2.17 — Save-source, inventory, and sync safety

- Profile discovery now finds all existing numeric Profile<N> slots instead of hardcoding Profile0–Profile2.
- SAF selection supports SaveData, individual Profile<N>, and direct footlong.base selections without mislabeling the profile.
- SAF writes are read-back verified; obsolete .json.gz documents are removed only after all replacement files verify.
- Persisted SAF URI state is atomic, and asynchronous picker permission failures are surfaced in the app log.
- Shizuku sync stages and replaces the complete Profile<N>/footlong.base directory, refuses to overwrite orphan recovery folders, and refuses to sync while H3VR2 is running.
- Inventory placement rejects malformed or overlapping saved rectangles, validates catalog footprint/bounds data, and skips intentionally unopened pages.
- Profile write rollback failures are surfaced instead of silently ignored.
- Added host-shell integration tests for Shizuku replacement, running-game refusal, and orphan recovery protection.

## v0.2.18 — Rebuilt APK and packaged catalog validation

- Build run [50447736864](https://github.com/goldenroar1804-dev/Yes/actions/runs/50447736864) succeeded.
- Regression suite: 42 passed.
- Packaged private archive smoke test: 16 modules imported, including the Kivy entry point.
- Packaged catalog loaded successfully: game version `20261203O`, 751 items, 23 flags.
- APK signature verification, zip alignment, and manifest inspection passed.
- Artifact archive SHA-256: `fc01d6b4eb8de7563eec7722ce627e5225c30cb9e08fe29fc2077a52a9d946ed`.
- The APK is debug-signed and still needs a real Quest 3 install and copied-save test.

## v0.2.19 — Final checksum-bearing Quest test APK

- CI build run [50447902290](https://github.com/goldenroar1804-dev/Yes/actions/runs/50447902290) succeeded.
- APK size: 38,264,124 bytes.
- APK SHA-256: `014f5565f4dd0f77495110ba0316dba93f555b8dca81f49aa14abe8038eae757`.
- Download artifact includes the APK and `SHA256SUMS.txt`.
- Artifact archive SHA-256: `e83e2bd6377240ed507f835755d5e3404cdbbddba6566325c8ddda05f6db4f8b`.
- Regression suite: 42 passed. Packaged startup smoke test imports 16 modules and loads catalog `20261203O` (751 items, 23 flags).
- APK signature verification, zip alignment, and manifest inspection passed.
- Still awaiting Quest 3 installation and copied-real-save validation.

## 2026-12-19 — Quest startup crash diagnostics
- Added first-instruction logging to the Kivy entry point before editor-module imports.
- Added stage markers for `main.py` entry, `App.build()`, editor construction, and the Kivy event loop.
- Uncaught Python exceptions and exceptions raised by `App.run()` are now appended to `Download/H3VR2SaveEditor_Backups/startup_crash.log` where Android storage permits.
- This is diagnostic instrumentation, not yet a confirmed Quest launch fix. No H3VR2 files or save data are changed.
