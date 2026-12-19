from __future__ import annotations

import importlib.util
import io
from pathlib import Path
import tarfile
import zipfile


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("package_android", ROOT / "tools" / "package_android.py")
package_android = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(package_android)


def _tar_bytes(entries):
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream, mode="w") as archive:
        for name, payload in entries:
            info = tarfile.TarInfo(name)
            info.size = len(payload)
            archive.addfile(info, io.BytesIO(payload))
    return stream.getvalue()


def _fake_original_apk(path: Path):
    private = _tar_bytes([
        ("main.pyc", b"old main bytecode"),
        ("h3vr2save/old.pyc", b"old module bytecode"),
        ("h3vr2save/app.pyc", b"original PySide6 helper bytecode"),
        ("catalog/catalog.json", b'{"items": []}'),
    ])
    with zipfile.ZipFile(path, "w") as apk:
        apk.writestr("AndroidManifest.xml", b"binary manifest placeholder")
        apk.writestr("lib/arm64-v8a/libpython3.14.so", b"python")
        apk.writestr("lib/arm64-v8a/libmain.so", b"launcher")
        apk.writestr("classes.dex", b"dex")
        apk.writestr("assets/private.tar", private)
        apk.writestr("META-INF/CERT.RSA", b"old signature")
        apk.writestr("META-INF/CERT.SF", b"old signature metadata")


def test_package_apk_compiles_source_and_preserves_original_runtime_assets(tmp_path):
    source = tmp_path / "source"
    (source / "h3vr2save").mkdir(parents=True)
    (source / "main.py").write_text("VALUE = 42\n", encoding="utf-8")
    (source / "h3vr2save" / "__init__.py").write_text("", encoding="utf-8")
    (source / "h3vr2save" / "editor.py").write_text("ANSWER = 42\n", encoding="utf-8")
    original = tmp_path / "original.apk"
    output = tmp_path / "rebuilt-unsigned.apk"
    _fake_original_apk(original)

    count = package_android.package_apk(original, source, output)

    assert count == 3
    with zipfile.ZipFile(output) as apk:
        assert apk.read("classes.dex") == b"dex"
        assert apk.read("lib/arm64-v8a/libpython3.14.so") == b"python"
        assert not any(name.startswith("META-INF/") for name in apk.namelist())
        with tarfile.open(fileobj=io.BytesIO(apk.read("assets/private.tar")), mode="r:*") as archive:
            names = set(archive.getnames())
            assert "main.pyc" in names
            assert "h3vr2save/__init__.pyc" in names
            assert "h3vr2save/editor.pyc" in names
            assert "catalog/catalog.json" in names
            assert "h3vr2save/old.pyc" not in names
            assert "h3vr2save/app.pyc" in names
            assert archive.extractfile("h3vr2save/app.pyc").read() == b"original PySide6 helper bytecode"


def test_package_apk_rejects_unsafe_private_tar_paths(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (source / "main.py").write_text("VALUE = 1\n", encoding="utf-8")
    original = tmp_path / "original.apk"
    output = tmp_path / "output.apk"
    _fake_original_apk(original)

    with zipfile.ZipFile(original, "a") as apk:
        apk.writestr("assets/evil.txt", b"test")
    unsafe = _tar_bytes([("../escape.pyc", b"bad"), ("main.pyc", b"old")])
    with zipfile.ZipFile(original, "w") as apk:
        apk.writestr("AndroidManifest.xml", b"manifest")
        apk.writestr("lib/arm64-v8a/libpython3.14.so", b"python")
        apk.writestr("lib/arm64-v8a/libmain.so", b"launcher")
        apk.writestr("assets/private.tar", unsafe)

    try:
        package_android.package_apk(original, source, output)
    except ValueError as exc:
        assert "Unsafe path" in str(exc)
    else:
        raise AssertionError("expected unsafe archive member to be rejected")
    assert not output.exists()
