#!/usr/bin/env python3
"""Extract and decompile the Python bytecode bundled in Save Editor v1.4.

The script never executes recovered code. It extracts .pyc files from
assets/private.tar, invokes a Python-3.14-capable pycdc binary, and checks
that each recovered source file parses under the selected Python interpreter.
"""
from __future__ import annotations

import argparse
import json
import io
import shutil
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path, PurePosixPath

EXPECTED_MAGIC = bytes.fromhex("2b0e0d0a")  # CPython 3.14
PRIVATE_TAR = "assets/private.tar"


def extract_pyc(apk_path: Path, output_dir: Path) -> list[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(apk_path) as apk:
        try:
            payload = apk.read(PRIVATE_TAR)
        except KeyError as exc:
            raise RuntimeError(f"APK is missing {PRIVATE_TAR}") from exc

    extracted: list[Path] = []
    # Android/python-for-android private archives may be compressed despite
    # the .tar suffix. r:* detects uncompressed tar, gzip, bzip2 and xz.
    try:
        archive_context = tarfile.open(fileobj=io.BytesIO(payload), mode="r:*")
    except tarfile.ReadError as exc:
        preview = payload[:16].hex()
        raise RuntimeError(
            f"{PRIVATE_TAR} is not a supported tar stream "
            f"(first 16 bytes={preview}); archive may use another compression format"
        ) from exc
    with archive_context as archive:
        for member in archive.getmembers():
            if not member.isfile() or not member.name.endswith(".pyc"):
                continue
            relative = PurePosixPath(member.name)
            if relative.is_absolute() or ".." in relative.parts:
                raise RuntimeError(f"Unsafe archive path: {member.name}")
            source = archive.extractfile(member)
            if source is None:
                raise RuntimeError(f"Cannot read archive member: {member.name}")
            data = source.read()
            if data[:4] != EXPECTED_MAGIC:
                raise RuntimeError(
                    f"{member.name} is not recognized Python 3.14 bytecode "
                    f"(magic={data[:4].hex()})"
                )
            destination = output_dir.joinpath(*relative.parts)
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(data)
            extracted.append(destination)

    if not extracted:
        raise RuntimeError("No .pyc modules were found in assets/private.tar")
    return sorted(extracted)


def decompile(files: list[Path], pycdc: str, pyc_root: Path,
              source_root: Path) -> dict:
    results = []
    for pyc in files:
        relative = pyc.relative_to(pyc_root)
        target = source_root / relative.with_suffix(".py")
        target.parent.mkdir(parents=True, exist_ok=True)
        process = subprocess.run(
            [pycdc, str(pyc), "-o", str(target)],
            text=True, capture_output=True, check=False,
        )
        exists = target.is_file()
        parses = False
        parse_error = None
        if exists:
            try:
                compile(target.read_text(encoding="utf-8"), str(target), "exec")
                parses = True
            except (SyntaxError, UnicodeError) as exc:
                parse_error = str(exc)

        results.append({
            "module": relative.as_posix(),
            "exitCode": process.returncode,
            "sourceWritten": exists,
            "parsesWithCurrentPython": parses,
            "stderr": process.stderr[-4000:],
            "parseError": parse_error,
        })

    return {
        "pythonVersion": sys.version,
        "pycdc": pycdc,
        "moduleCount": len(results),
        "successful": sum(r["exitCode"] == 0 and r["sourceWritten"] for r in results),
        "parseable": sum(r["parsesWithCurrentPython"] for r in results),
        "modules": results,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("apk", type=Path)
    parser.add_argument("--pycdc", default="pycdc")
    parser.add_argument("--out", type=Path, default=Path("recovery"))
    args = parser.parse_args()

    if not args.apk.is_file():
        parser.error(f"APK not found: {args.apk}")
    pyc_root = args.out / "pyc"
    source_root = args.out / "source"
    files = extract_pyc(args.apk, pyc_root)
    report = decompile(files, args.pycdc, pyc_root, source_root)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "recovery-report.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    print(
        f"Extracted {len(files)} modules; "
        f"{report['successful']} decompiler successes; "
        f"{report['parseable']} parse under Python {sys.version_info.major}."
    )
    return 0 if report["successful"] == len(files) else 1


if __name__ == "__main__":
    raise SystemExit(main())
