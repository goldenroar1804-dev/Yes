# Porting status — v1.4

## What was recovered from the APK

The APK's `assets/private.tar` contains these Python 3.14 bytecode modules:

- Application entry points: `main.pyc`, `h3vr2save/app.pyc`, `h3vr2save/__main__.pyc`
- Save service and catalog: `h3vr2save/service.pyc`, `h3vr2save/catalog.pyc`, `h3vr2save/levels.pyc`
- Save models: `h3vr2save/model/fields.pyc`, `guards.pyc`, `inventory.pyc`, `profile.pyc`, `errors.pyc`
- Device/storage: `h3vr2save/devices/adb.pyc`, `headset.pyc`, `quest_saf.pyc`, `shizuku_sync.pyc`
- Backups: `h3vr2save/backups/copier.pyc`, `store.pyc`
- Other UI/build helpers: `help_dialog.pyc`, `op_builds.pyc`

The archive also contains four catalog snapshots: `20261119E.json`, `20261124C.json`, `20261203K.json`, and `20261203O.json`.

## What is not yet ported

The original editable Python source was not present in the APK. The bytecode magic identifies Python 3.14, while the available build environment is Python 3.13. A reliable source decompilation and functional equivalence check therefore have not been completed.

No Android APK has been built from this repository yet. Do not install this workspace as if it were a finished app.

## Port acceptance checklist

- [ ] Recover or recreate editable Python source for the modules above.
- [ ] Add regression fixtures for each save section.
- [ ] Preserve unknown fields and original JSON formatting where practical.
- [ ] Implement SAF folder selection and profile discovery.
- [ ] Implement backup, restore, and atomic write.
- [ ] Port economy, XP/level, flags, VendOS, inventory, and loadout/build editing.
- [ ] Add Quest 3-sized controls and touch/controller-friendly navigation.
- [ ] Build an arm64 Android APK.
- [ ] Test against a copied save, never the only live save.
