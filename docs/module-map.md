# v1.4 module map

This map is based on filenames and package layout recovered from the APK. It is an inventory, not a claim that each module has been independently source-decompiled.

| Area | Recovered module(s) | Port responsibility |
|---|---|---|
| App/UI | `main.pyc`, `h3vr2save/app.pyc`, `help_dialog.pyc` | Screens, navigation, editor actions |
| Save service | `h3vr2save/service.pyc` | Load, validate, mutate, and save profiles |
| Save models | `model/fields.pyc`, `guards.pyc`, `inventory.pyc`, `profile.pyc`, `errors.pyc` | Typed save fields and validation |
| Catalog | `catalog.pyc`, `catalog/*.json` | Item metadata and search |
| Device access | `devices/adb.pyc`, `devices/headset.pyc`, `quest_saf.pyc`, `shizuku_sync.pyc` | Android/Quest file access |
| Backups | `backups/copier.pyc`, `backups/store.pyc` | Backup, restore, and safe copy |
| Levels/builds | `levels.pyc`, `op_builds.pyc` | Level values and loadout/build support |

## Save areas identified from the supplied save fixtures

The user's earlier save-file set included Economy, Experience, Flags, VendOS, Inventory, Cosmetics, Activities, Lessons, PlayStats, HubItemsAutosave, ScanData, and FacilityRunHistory JSON files. These should become regression fixtures after sensitive or personal data is removed.
