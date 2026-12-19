# v1.4 source recovery review

## Recovery result

GitHub Actions run [50442593827](https://github.com/goldenroar1804-dev/Yes/actions/runs/50442593827) completed successfully on `main` at commit `3954fb0e0ba159ac670a240dbc44475129e02c90`.

- 24 Python 3.14 bytecode modules extracted.
- 24 decompiler outputs written.
- 24 outputs passed syntax parsing.
- Recovery artifact: `h3vr2-save-editor-v1.4-source-recovery`.
- This is source recovery, not an APK build or Quest test.

## Recovered application structure

The recovered `main.py` is a Kivy application. Its visible sections include Economy/Experience, VendOS unlocks, Inventory, Flags, operation loadouts, live save scanning, and save-to-device actions. It imports the profile, fields, inventory, catalog, backup, service, Shizuku, and Quest storage modules.

Key modules:

- `h3vr2save/model/profile.py` — compressed profile JSON files under `footlong.base`.
- `h3vr2save/model/fields.py` — Economy, Experience, VendOS unlocks, Flags, and shop prices.
- `h3vr2save/model/inventory.py` — inventory page parsing, grid placement, and item insertion.
- `h3vr2save/catalog.py` — item and flag catalog.
- `h3vr2save/service.py` — guarded pull/edit/push flow.
- `h3vr2save/backups/` and `h3vr2save/devices/` — backup, ADB/headset operations.
- `quest_saf.py` and `shizuku_sync.py` — Android storage and Shizuku integration.

## Critical decompiler defects found

A successful syntax parse does **not** mean the recovered source is behaviorally correct. The recovery report explicitly marks these five modules as having incomplete decompilation warnings:

- `h3vr2save/app.py`
- `h3vr2save/backups/store.py`
- `h3vr2save/devices/adb.py`
- `h3vr2save/devices/headset.py`
- `h3vr2save/model/inventory.py`

Manual review found impossible placeholder expressions such as `return None(None)`, `raise None(None + '')`, and malformed boolean/generator logic in backup-manifest validation.

The inventory decompilation has a specific contract mismatch: `add_item` is annotated to return `(page, grid_position)`, and the UI unpacks it as `pg, spot`, but the recovered source returns only `page`. Its no-room path is also malformed. Inventory editing must not be enabled from this source until reconstructed.

Other suspicious output needs bytecode confirmation:

- `catalog.py` appears to invert the `boundsCenter` None check.
- `catalog.py` search appears to require a query to match both the item name and ID.
- `main.py` contains a no-op `try: pass` inside the save handler; the surrounding bytecode must be checked for lost instructions.
- `devices/headset.py` has a malformed generator/None call in game-process detection.

There is also an entrypoint question: recovered `main.py` is Kivy-based, while `h3vr2save/app.py` contains a PySide6 smoke-test/launcher path and references `h3vr2save.ui.main_window`, which was not among the recovered modules. The actual APK launch configuration must be checked.

## Integration rules

1. Keep the original v1.4 APK and its bytecode unchanged.
2. Preserve recovered `.pyc` files as authoritative evidence while repairing source.
3. Use Python 3.14 disassembly to resolve incomplete functions before replacing them.
4. Add regression tests for profile round-tripping, inventory placement, backup-manifest validation, and guarded device writes.
5. Do not enable live headset writes until backup/restore and run-state guards are verified.
6. Do not produce or label an APK as a replacement until it builds and passes a copied-save test.

## Next implementation order

1. Preserve recovered source, bytecode, disassembly, and reports in the repository.
2. Reconstruct incomplete and suspicious functions from bytecode control flow.
3. Verify the Kivy entrypoint and Android packaging metadata.
4. Run model and UI tests against synthetic save fixtures.
5. Build an arm64 APK, then test it on a copied Quest 3 save before considering installation.
