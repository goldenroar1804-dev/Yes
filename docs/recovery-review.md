# v1.4 source recovery review

## Recovery result

GitHub Actions run [50442593827](https://github.com/goldenroar1804-dev/Yes/actions/runs/50442593827) completed successfully on `main` at commit `3954fb0e0ba159ac670a240dbc44475129e02c90`.

- 24 Python 3.14 bytecode modules extracted.
- 24 decompiler outputs written.
- 24 outputs passed syntax parsing.
- Recovery artifact: `h3vr2-save-editor-v1.4-source-recovery`.
- This is source recovery, not an APK build or Quest test.

## What the recovered application contains

The recovered `main.py` is a Kivy application. Its visible sections include Economy/Experience, VendOS unlocks, Inventory, Flags, operation loadouts, live save scanning, and save-to-device actions. It imports the recovered profile, fields, inventory, catalog, backup, service, Shizuku, and Quest storage modules.

The recovery includes these key modules:

- `h3vr2save/model/profile.py` — reads and writes compressed profile JSON files under `footlong.base`.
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

Manual inspection also found impossible placeholder expressions emitted by the decompiler, including `return None(None)`, `raise None(None + '')`, and a malformed boolean/generator expression in backup-manifest validation. These are not safe to ship.

There is also a packaging/entrypoint question to resolve: recovered `main.py` is Kivy-based, while recovered `h3vr2save/app.py` contains a PySide6 smoke-test/launcher path and references `h3vr2save.ui.main_window`, which was not among the recovered modules. The actual APK launch configuration must be checked before choosing an entrypoint.

## Integration rules

1. Keep the original v1.4 APK and its bytecode unchanged.
2. Preserve the recovered `.pyc` files as the authoritative evidence while repairing source.
3. Use Python 3.14 disassembly to resolve every incomplete function before replacing it.
4. Add regression tests for profile round-tripping, inventory placement, backup manifest validation, and guarded device writes.
5. Do not enable live headset writes until backup/restore and run-state guards are verified.
6. Do not produce or label an APK as a replacement until it builds and passes a copied-save test.

## Next implementation order

1. Preserve recovered source and disassembly/report artifacts in the repository.
2. Reconstruct the five incomplete modules from bytecode control flow.
3. Verify the Kivy entrypoint and Android packaging metadata.
4. Run model and UI tests against synthetic save fixtures.
5. Build an arm64 APK, then test it on a copied Quest 3 save before considering installation.
