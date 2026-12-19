#!/usr/bin/env python3
"""Import-smoke-test the Python modules inside a rebuilt Kivy APK."""
from __future__ import annotations

import argparse
import importlib
import io
from pathlib import Path
import sys
import tarfile
import tempfile
import types
import zipfile


def _module(name: str, **attributes):
    module = types.ModuleType(name)
    for key, value in attributes.items():
        setattr(module, key, value)
    sys.modules[name] = module
    return module


def _install_kivy_stubs() -> None:
    class Widget:
        pass

    class App:
        pass

    kivy = _module("kivy")
    _module("kivy.app", App=App)
    _module("kivy.clock", Clock=types.SimpleNamespace())
    core = _module("kivy.core")
    core.__path__ = []
    _module("kivy.core.window", Window=types.SimpleNamespace(clearcolor=None))
    uix = _module("kivy.uix")
    uix.__path__ = []
    _module("kivy.uix.boxlayout", BoxLayout=Widget)
    _module("kivy.uix.gridlayout", GridLayout=Widget)
    _module("kivy.uix.scrollview", ScrollView=Widget)
    _module("kivy.uix.label", Label=Widget)
    _module("kivy.uix.textinput", TextInput=Widget)
    _module("kivy.uix.button", Button=Widget)
    _module("kivy.uix.togglebutton", ToggleButton=Widget)
    _module("kivy.uix.popup", Popup=Widget)
    _module("kivy.utils", platform="linux")
    kivy.__path__ = []


def smoke_test(apk_path: Path) -> list[str]:
    with zipfile.ZipFile(apk_path, "r") as apk:
        payload = apk.read("assets/private.tar")

    with tempfile.TemporaryDirectory(prefix="h3vr2-pyc-smoke-") as temp:
        root = Path(temp)
        with tarfile.open(fileobj=io.BytesIO(payload), mode="r:*") as archive:
            archive.extractall(root, filter="data")
        if not (root / "main.pyc").is_file():
            raise RuntimeError("Packaged private archive has no main.pyc entry point")

        _install_kivy_stubs()
        sys.path.insert(0, str(root))
        try:
            names = [
                "h3vr2save.catalog",
                "h3vr2save.model.profile",
                "h3vr2save.model.fields",
                "h3vr2save.model.inventory",
                "h3vr2save.backups.copier",
                "h3vr2save.backups.store",
                "h3vr2save.devices.adb",
                "h3vr2save.devices.headset",
                "h3vr2save.devices.saf_cache",
                "h3vr2save.devices.save_sources",
                "h3vr2save.service",
                "quest_saf",
                "shizuku_sync",
                "op_builds",
                "help_dialog",
                "main",
            ]
            imported = []
            for name in names:
                module = importlib.import_module(name)
                module_file = Path(module.__file__).resolve()
                if root not in module_file.parents and module_file != root / "main.pyc":
                    raise RuntimeError(f"{name} loaded outside the packaged archive: {module_file}")
                imported.append(name)
            main = sys.modules["main"]
            if not hasattr(main, "H3VR2EditorApp") or not hasattr(main, "FacilityEditor"):
                raise RuntimeError("Kivy entry point did not define the expected app and editor classes")
            catalog = main._load_cat()
            if catalog is None or not catalog.items:
                raise RuntimeError("The packaged catalog directory is missing or contains no items")
            print(f"Packaged catalog loaded: {catalog.game_version}, {len(catalog.items)} items, {len(catalog.flags)} flags")
            if getattr(sys.modules["kivy.core.window"].Window, "clearcolor", None) is None:
                raise RuntimeError("Kivy window initialization did not execute")
            return imported
        finally:
            sys.path.remove(str(root))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apk", required=True, type=Path)
    args = parser.parse_args()
    imported = smoke_test(args.apk)
    print(f"Private archive startup smoke test passed: {len(imported)} modules imported")
    for name in imported:
        print(f"  OK {name}")


if __name__ == "__main__":
    main()
