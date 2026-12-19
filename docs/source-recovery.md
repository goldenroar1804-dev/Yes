# Recovering the original v1.4 source

The supplied v1.4 APK contains CPython 3.14 bytecode in
`assets/private.tar`, not editable `.py` source files. Its bytecode magic is
`2b0e0d0a`.

This repository now includes `tools/recover_original.py`, which:

1. Reads the APK as a ZIP archive and extracts only `.pyc` members from
   `assets/private.tar`.
2. Rejects unexpected bytecode versions and unsafe archive paths.
3. Runs a Python 3.14-compatible `pycdc` executable without executing the
   recovered program.
4. Checks whether each recovered module parses and writes a JSON report.

## Run in GitHub Actions

The workflow **Recover v1.4 Python source** is manually triggered and expects a
direct HTTPS download URL for the original APK. It uses pycdc-rs v0.8.4, then
uploads the recovered files and report as a temporary Actions artifact.

Do not publish the recovered files as a working app without reviewing them.
Decompiler output must be checked against the bytecode and the original
application's behavior; syntactically valid source is not proof of equivalence.

## After recovery

The next work is to compare the recovered modules with the existing port,
restore the original UI and save-management behavior, then make small,
testable changes. Only after that should the Android packaging workflow be
reconnected. No rebuilt APK is produced by this recovery workflow.
