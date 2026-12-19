# H3VR2 Save Editor — Port

This repository is the working port of **H3VR2 Save Editor v1.4** for the Quest/Android workflow.

## Current status

- Original APK inspected: `H3VR2-SaveEditor-v1.4.apk`
- The APK packages a Python 3.14 application in `assets/private.tar`.
- The package contains compiled Python bytecode (`.pyc`), not the original editable `.py` sources.
- The embedded payload includes the save model, inventory handling, catalog, profile/service layer, Quest SAF and ADB/Shizuku device integrations, backup/restore modules, and build/loadout support.
- The embedded catalog snapshots are dated 2026-11-19, 2026-11-24, and 2026-12-03.

## Important

This repository is a source-port workspace, not yet a rebuilt APK. The original compiled bytecode cannot be treated as editable source code, and a successful Android build has not yet been produced. Keep the original v1.4 APK unchanged as a recovery copy.

## Planned port layout

- `app/` — Android application shell and Quest-friendly UI
- `h3vr2save/` — save parsing, validation, editing, and serialization
- `catalog/` — embedded item catalog snapshots
- `tests/` — fixtures and regression tests
- `docs/` — reverse-engineering and port notes

## Safety requirements

- Never overwrite a profile without making a verified backup.
- Preserve unknown JSON fields when editing a save.
- Validate the edited save before writing it back.
- Use Android Storage Access Framework (SAF) for user-selected save folders.
- Do not claim Shizuku/ADB access is available unless it is detected at runtime.
