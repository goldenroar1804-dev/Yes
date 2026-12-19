#!/usr/bin/env python3
"""Rebuild the original Kivy APK's private Python archive from reviewed source.

This preserves the original Android runtime and manifest. The resulting APK is
unsigned; a separate Android SDK step must zipalign and sign it.
"""
from __future__ import annotations

import argparse
import importlib.util
import io
import os
from pathlib import Path, PurePosixPath
import py_compile
import shutil
import tarfile
import tempfile
import zipfile


APK_ARCHIVE = "assets/private.tar"
REQUIRED_APK_ENTRIES = (
    "AndroidManifest.xml",
    "lib/arm64-v8a/libpython3.14.so",
    "lib/arm64-v8a/libmain.so",
)
SIGNATURE_SUFFIXES = (".RSA", ".DSA", ".EC", ".SF", ".MF")
PRESERVE_ORIGINAL_BYTECODE = {"h3vr2save/app.py"}


def _safe_extract_private_tar(payload: bytes, destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    seen: set[str] = set()
    with tarfile.open(fileobj=io.BytesIO(payload), mode="r:*") as archive:
        for member in archive.getmembers():
            name = member.name
            rel = PurePosixPath(name)
            if not name or rel.is_absolute() or any(part in ("", ".", "..") for part in rel.parts):
                raise ValueError(f"Unsafe path in private archive: {name!r}")
            normalized = rel.as_posix()
            if normalized in seen:
                raise ValueError(f"Duplicate path in private archive: {normalized}")
            seen.add(normalized)
            target = destination.joinpath(*rel.parts)
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            if not member.isfile():
                raise ValueError(f"Unsupported non-file entry in private archive: {name!r}")
            target.parent.mkdir(parents=True, exist_ok=True)
            source = archive.extractfile(member)
            if source is None:
                raise ValueError(f"Could not read private archive entry: {name}")
            with source, target.open("xb") as output:
                shutil.copyfileobj(source, output)
            target.chmod(member.mode & 0o777)


def _compile_recovered_sources(source_root: Path, staging_root: Path) -> int:
    source_root = source_root.resolve()
    sources = sorted(
        p for p in source_root.rglob("*.py")
        if "__pycache__" not in p.parts
        and p.relative_to(source_root).as_posix() not in PRESERVE_ORIGINAL_BYTECODE
    )
    if not sources:
        raise ValueError(f"No Python source files found under {source_root}")
    if not (source_root / "main.py").is_file():
        raise ValueError("Recovered source is missing the top-level main.py entry point")

    for old in staging_root.rglob("*.pyc"):
        relative_source = old.relative_to(staging_root).with_suffix(".py").as_posix()
        if relative_source not in PRESERVE_ORIGINAL_BYTECODE:
            old.unlink()

    for source in sources:
        relative = source.relative_to(source_root)
        output = staging_root / relative.with_suffix(".pyc")
        output.parent.mkdir(parents=True, exist_ok=True)
        py_compile.compile(
            str(source),
            cfile=str(output),
            dfile=relative.as_posix(),
            doraise=True,
            optimize=0,
        )
    entry = staging_root / "main.pyc"
    if not entry.is_file():
        raise ValueError("Compilation did not produce main.pyc")
    return len(sources)


def _build_private_tar(staging_root: Path) -> bytes:
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream, mode="w", format=tarfile.GNU_FORMAT) as archive:
        paths = sorted(staging_root.rglob("*"), key=lambda p: (len(p.relative_to(staging_root).parts), p.as_posix()))
        for path in paths:
            relative = path.relative_to(staging_root).as_posix()
            archive.add(path, arcname=relative, recursive=False)
    return stream.getvalue()


def _is_old_signature(name: str) -> bool:
    upper = name.upper()
    return upper.startswith("META-INF/") and upper.endswith(SIGNATURE_SUFFIXES)


def package_apk(apk_path: Path, source_root: Path, output_path: Path) -> int:
    apk_path, source_root, output_path = map(Path, (apk_path, source_root, output_path))
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(apk_path, "r") as original:
        names = set(original.namelist())
        missing = [name for name in REQUIRED_APK_ENTRIES if name not in names]
        if APK_ARCHIVE not in names or missing:
            raise ValueError(f"Input is not the expected original Kivy APK; missing: {missing or [APK_ARCHIVE]}")
        old_tar_info = original.getinfo(APK_ARCHIVE)
        old_tar = original.read(APK_ARCHIVE)

    with tempfile.TemporaryDirectory(prefix="h3vr2-private-") as temp:
        staging = Path(temp) / "private"
        _safe_extract_private_tar(old_tar, staging)
        if not (staging / "main.pyc").is_file():
            raise ValueError("Original private archive does not contain main.pyc")
        count = _compile_recovered_sources(source_root, staging)
        new_tar = _build_private_tar(staging)

    temporary_output = output_path.with_name(output_path.name + ".tmp")
    try:
        with zipfile.ZipFile(apk_path, "r") as original, zipfile.ZipFile(
            temporary_output, "w", allowZip64=True
        ) as rebuilt:
            rebuilt.comment = original.comment
            for info in original.infolist():
                if info.filename == APK_ARCHIVE or _is_old_signature(info.filename):
                    continue
                rebuilt.writestr(info, original.read(info.filename))
            tar_info = zipfile.ZipInfo(APK_ARCHIVE, date_time=old_tar_info.date_time)
            tar_info.compress_type = old_tar_info.compress_type
            tar_info.external_attr = old_tar_info.external_attr
            tar_info.create_system = old_tar_info.create_system
            rebuilt.writestr(tar_info, new_tar)
        with zipfile.ZipFile(temporary_output, "r") as check:
            if APK_ARCHIVE not in check.namelist():
                raise ValueError("Rebuilt APK is missing assets/private.tar")
            if any(_is_old_signature(n) for n in check.namelist()):
                raise ValueError("Stale APK signature files were not removed")
            with tarfile.open(fileobj=io.BytesIO(check.read(APK_ARCHIVE)), mode="r:*") as archive:
                compiled = set(archive.getnames())
                if "main.pyc" not in compiled:
                    raise ValueError("Rebuilt private archive is missing main.pyc")
                expected = {
                    p.relative_to(source_root).with_suffix(".pyc").as_posix()
                    for p in source_root.rglob("*.py")
                    if "__pycache__" not in p.parts
                    and p.relative_to(source_root).as_posix() not in PRESERVE_ORIGINAL_BYTECODE
                }
                preserved = {
                    Path(name).with_suffix(".pyc").as_posix()
                    for name in PRESERVE_ORIGINAL_BYTECODE
                }
                missing_preserved = sorted(preserved - compiled)
                if missing_preserved:
                    raise ValueError(f"Required original bytecode was not preserved: {missing_preserved}")
                missing_modules = sorted(expected - compiled)
                if missing_modules:
                    raise ValueError(f"Compiled modules missing from private archive: {missing_modules}")
        os.replace(temporary_output, output_path)
    finally:
        temporary_output.unlink(missing_ok=True)
    return count


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apk", required=True, type=Path, help="Original v1.4 APK")
    parser.add_argument("--source", required=True, type=Path, help="Recovered Python source root")
    parser.add_argument("--output", required=True, type=Path, help="Output unsigned APK path")
    args = parser.parse_args()
    count = package_apk(args.apk, args.source, args.output)
    print(f"Packaged {count} Python modules into {args.output}")
    print("APK is unsigned; zipalign and sign it with Android build-tools before installation.")


if __name__ == "__main__":
    main()
