# Porting status — H3VR2 Save Editor v1.4

## Original APK recovery — complete

GitHub Actions run [50442593827](https://github.com/goldenroar1804-dev/Yes/actions/runs/50442593827) succeeded on `main` at commit `3954fb0e0ba159ac670a240dbc44475129e02c90`.

- [x] Downloaded the original v1.4 APK from the pinned HTTPS release URL.
- [x] Verified the APK SHA-256 against the known original.
- [x] Extracted 24 Python 3.14 bytecode modules from `assets/private.tar`.
- [x] Generated 24 decompiler source files.
- [x] All 24 source files passed syntax parsing.
- [x] Uploaded the recovery artifact.

## Review findings

The recovered `main.py` is the original Kivy-style editor UI. It exposes Economy/Experience, VendOS unlocks, Inventory, Flags, operation loadouts, save scanning, and save-to-device flows.

Five modules have explicit decompiler-incomplete warnings:

- `h3vr2save/app.py`
- `h3vr2save/backups/store.py`
- `h3vr2save/devices/adb.py`
- `h3vr2save/devices/headset.py`
- `h3vr2save/model/inventory.py`

Manual review found invalid decompiler placeholders in app startup, inventory no-room handling, headset detection, and backup-manifest validation. The PySide6 helper in `h3vr2save/app.py` also references a UI package that was not recovered, while `main.py` is Kivy-based. The actual Android entrypoint still needs confirmation.

See [docs/recovery-review.md](docs/recovery-review.md). The next recovery run now adds Python 3.14 bytecode disassembly and retains its evidence artifact for 90 days.

## Remaining work

- [ ] Disassemble and reconstruct every incomplete or suspicious function.
- [ ] Confirm the actual APK launcher/entrypoint and Android packaging configuration.
- [ ] Restore the complete original UI and all save-management features in editable source.
- [ ] Verify inventory placement and store/economy editing against real copied save fixtures.
- [ ] Add regression tests for profile round-tripping, backups, inventory, and guarded writes.
- [ ] Build an arm64 Android APK.
- [ ] Install and test on Quest 3 using a copied save; verify backup/restore before any live write.

**No rebuilt APK has been produced.** The original APK remains untouched and should remain the installed fallback until a replacement passes testing.
