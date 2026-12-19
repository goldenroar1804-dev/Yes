# Recovering the original v1.4 source

The original v1.4 APK contains CPython 3.14 bytecode in `assets/private.tar`,
not editable Python source. The bytecode magic is `2b0e0d0a`.

## Recovery workflow

The manual GitHub Actions workflow **Recover v1.4 Python source**:

1. Downloads the original APK from a direct HTTPS URL.
2. Extracts the embedded `.pyc` modules without executing them.
3. Uses the pinned pycdc-rs v0.8.4 binary to generate source.
4. Checks whether recovered modules parse.
5. Runs `tools/audit_recovered.py` under Python 3.14 to disassemble every
   recovered code object and identify suspicious decompiler output.
6. Uploads source, bytecode, disassembly, and reports as a 90-day artifact.

The workflow is manually triggered and expects a direct HTTPS download URL.
The APK attached to a ChatGPT conversation is not automatically available to
GitHub Actions.

## Important limitation

A successful decompilation or syntax parse does not prove the source matches
the original program. The first successful recovery produced 24 source modules,
but five carry explicit incomplete-decompilation warnings. Manual review also
found malformed expressions in important app, inventory, headset, and backup
paths. These must be reconstructed from bytecode disassembly and tested before
packaging.

See `docs/recovery-review.md` for the initial findings.

## After recovery

Preserve original bytecode as evidence. Reconstruct incomplete functions,
confirm the Android entrypoint and packaging metadata, restore the original UI,
and add regression tests using copied save fixtures. Only then build an arm64
APK and test it on Quest 3. The recovery workflow does not build an APK.
