# Changelog

## v0.1.1 — Original APK recovery preparation

- Added a safe extractor for the original v1.4 APK's Python 3.14 bytecode.
- Added a manual GitHub Actions workflow to recover source with pycdc-rs v0.8.4.
- Added a checksum check for the pinned Linux decompiler binary.
- Restricted the workflow's APK download input to HTTPS.
- Added source-recovery documentation and updated the project status.

### Not included

- No rebuilt or modified APK.
- No recovered source artifact yet; the workflow still needs to be run with an accessible direct HTTPS URL for the original APK.
- No Quest 3 installation or save-editing test has been completed.
