# H3VR2 Save Editor — v1.4 recovery workspace

This repository is being used to recover and extend the original
**H3VR2 Save Editor v1.4** application for Quest/Android. The original APK is
the application to preserve; this workspace is not intended to replace it with
a separate web-style editor.

## Original application

The supplied APK is an installable Android app. Its embedded Python 3.14
modules are compiled bytecode in `assets/private.tar`, rather than editable
Python source files.

## Current recovery path

- `tools/recover_original.py` extracts the original bytecode and invokes a
  Python 3.14-capable decompiler.
- `.github/workflows/recover-original.yml` runs that process in GitHub Actions.
- `docs/source-recovery.md` documents the workflow and review requirements.

The manual workflow requires a direct HTTPS download URL for the original APK.
The file attached in a ChatGPT conversation is not automatically accessible to
GitHub Actions.

## Current status

Source recovery is prepared but has not yet been run against the APK in Actions.
The recovered modules must be reviewed before integration. No rebuilt APK has
been produced or tested on Quest 3 yet.

Keep the original v1.4 APK unchanged as the working recovery copy until a
replacement has been built and tested.

## Safety requirements

- Never overwrite a profile without making a verified backup.
- Preserve unknown JSON fields when editing a save.
- Validate edited saves before writing them back.
- Use Android Storage Access Framework (SAF) for user-selected save folders.
- Do not claim Shizuku/ADB access is available unless detected at runtime.
