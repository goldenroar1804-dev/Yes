# Changelog

## v0.1.5 — Preserve recovered source and bytecode

- Updated the recovery workflow to disassemble every recovered Python 3.14 code object.
- Added an automated source/bytecode audit report.
- Added a repository-preservation step for recovered source, original bytecode, disassembly, and reports under `recovered/v1.4/`.
- Increased recovery artifact retention to 90 days.
- Documented the inventory return-contract mismatch and other critical decompiler defects.

### Not included

- No rebuilt or modified APK.
- No Quest 3 install or live save-editing test.
- Recovered source remains under review and is not ready to ship.

## v0.2.0 — Recovered logic repair

- Repaired catalog bounds-center parsing and name/ID search.
- Reconstructed inventory add-item return values and no-room error from bytecode disassembly.
- Added regression tests and CI workflow for recovered catalog/inventory behavior.
- No APK rebuilt or released in this update.
