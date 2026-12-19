# Porting status — v1.4 recovery

## Original APK inspection

The supplied `H3VR2-SaveEditor-v1.4.apk` is an installable Android application.
Its `assets/private.tar` contains the original app's Python 3.14 bytecode,
including the application, save model, inventory, catalog, device/storage,
backup, and UI helper modules. The bytecode magic is `2b0e0d0a`.

## Recovery work added

- `tools/recover_original.py` safely extracts the bundled `.pyc` modules.
- `.github/workflows/recover-original.yml` provides a manual recovery job.
- `docs/source-recovery.md` explains the process and its limitations.
- The workflow uses pycdc-rs v0.8.4, which supports Python 3.14 bytecode.
- Recovered code is not executed; each module is checked for syntax and a
  JSON report is produced.

The recovery workflow still needs a direct HTTPS download URL for the original
APK. The APK attached to this conversation is not automatically available to
GitHub Actions.

## What is not yet complete

- [ ] Run the source-recovery workflow against the original APK.
- [ ] Review every recovered module against the bytecode and original behavior.
- [ ] Restore the original UI and all existing save-editing features in source.
- [ ] Implement and verify the requested inventory/store improvements.
- [ ] Build an arm64 Android APK from the recovered application.
- [ ] Test installation and editing on Quest 3 using copied save files.

No rebuilt APK has been produced by this update. Do not install the port workspace
as if it were the original or a finished replacement.
