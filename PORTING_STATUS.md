# Porting status — H3VR2 Save Editor v1.4

## Original APK recovery — complete

GitHub Actions run [50442593827](https://github.com/goldenroar1804-dev/Yes/actions/runs/50442593827) succeeded on `main` at commit `3954fb0e0ba159ac670a240dbc44475129e02c90`.

- [x] Downloaded the original v1.4 APK from the pinned HTTPS release URL.
- [x] Verified the APK SHA-256 against the known original.
- [x] Extracted 24 Python 3.14 bytecode modules from `assets/private.tar`.
- [x] Generated 24 decompiler source files.
- [x] All 24 source files passed syntax parsing.
- [x] Uploaded the initial recovery artifact.

## Review findings

The recovered `main.py` is the original Kivy-style editor UI. It exposes Economy/Experience, VendOS unlocks, Inventory, Flags, operation loadouts, save scanning, and save-to-device flows.

Five modules have explicit decompiler-incomplete warnings:

- `h3vr2save/app.py`
- `h3vr2save/backups/store.py`
- `h3vr2save/devices/adb.py`
- `h3vr2save/devices/headset.py`
- `h3vr2save/model/inventory.py`

Manual review found malformed placeholders in app startup, inventory no-room handling, headset detection, and backup-manifest validation. The recovered inventory add function also violates its own return contract: the UI expects a page and grid position, but the decompiled function returns only a page. The PySide6 helper references a UI package not recovered, while `main.py` is Kivy-based.

See [docs/recovery-review.md](docs/recovery-review.md).

## Next recovery run

The updated workflow now:
- Disassembles all Python 3.14 bytecode with `tools/audit_recovered.py`.
- Preserves the recovered source, original `.pyc` files, disassembly, and reports under `recovered/v1.4/` in the repository.
- Retains the full Actions artifact for 90 days.

This updated workflow has been committed but has **not yet been run**. The next manual run on `main` is required to populate `recovered/v1.4/`.

## Remaining work

- [ ] Run the updated recovery workflow and preserve source/bytecode/disassembly in the repository.
- [ ] Reconstruct every incomplete or suspicious function from bytecode control flow.
- [ ] Confirm the actual APK launcher/entrypoint and Android packaging configuration.
- [ ] Restore the complete original UI and save-management behavior in editable source.
- [ ] Verify inventory placement and store/economy editing against copied save fixtures.
- [ ] Add regression tests for profile round-tripping, backups, inventory, and guarded writes.
- [ ] Build an arm64 Android APK.
- [ ] Install and test on Quest 3 using a copied save.

**No rebuilt APK has been produced.** Keep the original APK untouched as the installed fallback until a replacement passes testing.

## Recovered logic repairs

- [x] Corrected catalog `boundsCenter` parsing and made catalog search match either item names or IDs.
- [x] Repaired the recovered inventory add operation using the original bytecode disassembly: it now returns the selected page and grid position and raises `NoRoomError` when no page has space.
- [x] Added regression tests for catalog lookup, inventory placement across pages, inventory listing, and full-page errors.
- [ ] Reconstruct remaining incomplete modules and validate all save mutations against real copied profiles before producing an APK.
