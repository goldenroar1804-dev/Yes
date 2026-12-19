# H3VR2 Save Editor — v1.4 recovery workspace

This repository is recovering and extending the original **H3VR2 Save Editor
v1.4** application for Quest/Android. The original APK remains the reference
application; this is not intended to replace it with a separate web-style editor.

## Original application

The APK embeds CPython 3.14 bytecode in `assets/private.tar`. The successful
recovery run extracted 24 modules and generated decompiler source for all 24.
The recovered UI entrypoint is Kivy-based and contains Economy/Experience,
VendOS, Inventory, Flags, operation loadouts, save scanning, and device-save
actions.

## Recovery and review

- `tools/recover_original.py` extracts and decompiles the embedded modules.
- `tools/audit_recovered.py` disassembles Python 3.14 bytecode and flags
  suspicious decompiler output without executing the application.
- `docs/recovery-review.md` records the initial source review and known defects.
- `.github/workflows/recover-original.yml` runs recovery and uploads the
  source, original bytecode, disassembly, and reports for 90 days.

See `docs/source-recovery.md` for the recovery process and
`PORTING_STATUS.md` for the current build/test status.

## Important

A rebuilt Quest test APK has now been produced. The latest build (run
[50447902290](https://github.com/goldenroar1804-dev/Yes/actions/runs/50447902290))
passed 42 regression tests, imported 16 modules from the packaged Python
archive, and loaded the bundled catalog (751 items, 23 flags). Signature,
alignment, and manifest checks passed.

The app has **not** yet been installed or tested on a physical Quest 3, and
inventory/store editing has not yet been verified against a copied real game
save. Keep the original v1.4 APK unchanged as a rollback copy.

## Save safety requirements

- Never overwrite a profile without a verified backup.
- Preserve unknown JSON fields.
- Validate edited saves before writing them back.
- Use Android Storage Access Framework (SAF) for user-selected save folders.
- Detect Shizuku/ADB access at runtime; never assume it is available.


## Quest APK packaging

The manual `Build Quest APK from original v1.4 runtime` workflow downloads the checksum-pinned original APK, compiles reviewed Python 3.14 source into the existing `assets/private.tar`, preserves the original Kivy/SDL2/arm64 runtime and Android manifest, then zipaligns and signs a sideloadable artifact. The output is debug-signed with a workflow-generated key, so it cannot update an install signed with the original developer key; keep the original APK file as the rollback copy. The latest CI APK artifact is run [50447902290](https://github.com/goldenroar1804-dev/Yes/actions/runs/50447902290). It includes `H3VR2-SaveEditor-v1.4-Quest3.apk` and `SHA256SUMS.txt`. APK SHA-256: `014f5565f4dd0f77495110ba0316dba93f555b8dca81f49aa14abe8038eae757`. It is debug-signed with a generated key and cannot update an original-publisher-signed install; uninstall only the old Save Editor app if Android rejects the signature, and keep the original APK for rollback.
