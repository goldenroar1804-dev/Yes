from __future__ import annotations

import gzip
import json
import random
import pytest
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "recovered" / "v1.4" / "source"
sys.path.insert(0, str(ROOT))

from h3vr2save.catalog import Catalog, CatalogItem, _item
from h3vr2save.model.inventory import NoRoomError, add_item, list_inventory
from h3vr2save.model.profile import Profile, SUBDIR, SUFFIX


class FakeProfile:
    def __init__(self, data):
        self._data = data

    def names(self):
        return list(self._data)

    def data(self, name):
        import copy
        return copy.deepcopy(self._data[name])

    def set_data(self, name, value):
        self._data[name] = value


def make_item(item_id="test/rifle", footprint=(2, 1)):
    return CatalogItem(
        id=item_id, name="Test Rifle", kind="firearm", folders=["Weapons"],
        hidden=False, footprint=footprint, spawnable=True, storable=True,
        bounds_center=(0.0, 0.0, 0.0),
    )


def test_catalog_bounds_center_and_search():
    item = _item({"id": "weapons/rifle", "boundsCenter": [1, 2, 3]})
    assert item.bounds_center == (1, 2, 3)
    catalog = Catalog("v", [item], [], {})
    assert catalog.search("RIFLE") == [item]
    assert catalog.search("weapons/") == [item]


def test_add_item_returns_page_and_grid_position():
    profile = FakeProfile({"Inventory": {"InventoryPages": [
        {"gridSize": [4, 3], "items": []},
    ]}})
    page, position = add_item(profile, make_item(), rng=random.Random(7))
    assert (page, position) == (0, (0, 0))
    entries = list_inventory(profile, Catalog("v", [make_item()], [], {}))
    assert len(entries) == 1
    assert entries[0].rect_min == (0, 0)
    assert entries[0].rect_size == (2, 1)


def test_add_item_uses_later_page_when_first_is_full():
    profile = FakeProfile({"Inventory": {"InventoryPages": [
        {"gridSize": [1, 1], "items": [{"rectMin": [0, 0], "rectSize": [1, 1]}]},
        {"gridSize": [4, 3], "items": []},
    ]}})
    page, position = add_item(profile, make_item(), rng=random.Random(7))
    assert (page, position) == (1, (0, 0))


def test_add_item_raises_clear_error_when_no_room():
    profile = FakeProfile({"Inventory": {"InventoryPages": [
        {"gridSize": [1, 1], "items": [{"rectMin": [0, 0], "rectSize": [1, 1]}]},
    ]}})
    try:
        add_item(profile, make_item(), rng=random.Random(7))
    except NoRoomError as exc:
        assert "no room" in str(exc).lower()
    else:
        raise AssertionError("expected NoRoomError")


def _profile_file(folder: Path, name: str, data: dict) -> None:
    base = folder / SUBDIR
    base.mkdir(parents=True, exist_ok=True)
    envelope = {"Version": 1, "Data": data, "UnknownEnvelopeField": "preserve"}
    (base / (name + SUFFIX)).write_bytes(
        gzip.compress(json.dumps(envelope).encode("utf-8"), mtime=0)
    )


def test_profile_write_keeps_staged_files_until_replace_and_round_trips(tmp_path):
    _profile_file(tmp_path, "Economy", {"Money": 10, "Other": "keep"})
    profile = Profile.load(tmp_path)
    changed = profile.data("Economy")
    changed["Money"] = 99
    profile.set_data("Economy", changed)

    written = profile.write(tmp_path)

    assert written == [tmp_path / SUBDIR / ("Economy" + SUFFIX)]
    assert profile.dirty() == set()
    reloaded = Profile.load(tmp_path)
    assert reloaded.data("Economy") == {"Money": 99, "Other": "keep"}
    envelope = json.loads(gzip.decompress(written[0].read_bytes()))
    assert envelope["UnknownEnvelopeField"] == "preserve"


def test_profile_write_does_nothing_when_clean(tmp_path):
    _profile_file(tmp_path, "Economy", {"Money": 10})
    profile = Profile.load(tmp_path)
    assert profile.write(tmp_path) == []
    assert profile.dirty() == set()


def _runner_with_responses(*responses):
    pending = list(responses)

    def run(args, timeout=120):
        rc, out, err = pending.pop(0)
        return rc, out.encode(), err.encode()

    return run


def test_headset_running_check_uses_pidof_when_available():
    from h3vr2save.devices.headset import Headset

    headset = Headset(_runner_with_responses((0, "1234\n", "")), "quest")
    assert headset.is_game_running() is True


def test_headset_running_check_falls_back_to_process_list():
    from h3vr2save.devices.headset import Headset

    headset = Headset(_runner_with_responses(
        (127, "", "pidof: not found"),
        (0, "USER PID NAME\nroot 123 com.rustltd.h3vr2\n", ""),
    ), "quest")
    assert headset.is_game_running() is True


def test_headset_running_check_reports_not_running_from_process_list():
    from h3vr2save.devices.headset import Headset

    headset = Headset(_runner_with_responses(
        (127, "", "pidof: not found"),
        (0, "USER PID NAME\nroot 123 com.other.app\n", ""),
    ), "quest")
    assert headset.is_game_running() is False


def _make_backup_manifest(folder: Path, profile=2, md5s=None):
    import json
    from h3vr2save.backups.store import MANIFEST

    (folder / "Profile2" / SUBDIR).mkdir(parents=True, exist_ok=True)
    manifest = {
        "format": 1,
        "created": "2026-12-19T12:00:00",
        "source": "folder",
        "serial": None,
        "game_version": None,
        "profile": profile,
        "md5s": md5s if md5s is not None else {"footlong.base/Economy.json.gz": "a" * 32},
    }
    (folder / MANIFEST).write_text(json.dumps(manifest), encoding="utf-8")


def test_backup_manifest_reads_valid_backup_and_filters_os_metadata(tmp_path):
    from h3vr2save.backups.store import _read_manifest

    _make_backup_manifest(tmp_path, md5s={
        "footlong.base/Economy.json.gz": "a" * 32,
        "footlong.base/.DS_Store": "b" * 32,
    })
    backup = _read_manifest(tmp_path)
    assert backup is not None
    assert backup.profile == 2
    assert set(backup.md5s) == {"footlong.base/Economy.json.gz"}


def test_backup_manifest_rejects_bool_profile(tmp_path):
    from h3vr2save.backups.store import _read_manifest

    _make_backup_manifest(tmp_path, profile=True)
    assert _read_manifest(tmp_path) is None


def test_backup_manifest_rejects_non_string_checksum_entries(tmp_path):
    from h3vr2save.backups.store import _read_manifest

    _make_backup_manifest(tmp_path, md5s={"file": 123})
    assert _read_manifest(tmp_path) is None


def _zip_bytes(entries):
    import io
    import zipfile

    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as archive:
        for name, content in entries:
            archive.writestr(name, content)
    return stream.getvalue()


class _FakeResponse:
    def __init__(self, payload):
        import io
        self._stream = io.BytesIO(payload)
        self.headers = {"Content-Length": str(len(payload))}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, size=-1):
        return self._stream.read(size)


def test_download_platform_tools_downloads_before_opening_zip(tmp_path, monkeypatch):
    from h3vr2save.devices import adb

    payload = _zip_bytes([("platform-tools/adb", "fake adb binary")])
    monkeypatch.setattr(adb.urllib.request, "urlopen", lambda *a, **k: _FakeResponse(payload))
    progress = []
    exe = adb.download_platform_tools(tmp_path, lambda done, total: progress.append((done, total)))

    assert exe.read_text() == "fake adb binary"
    assert progress[-1] == (len(payload), len(payload))
    assert not (tmp_path / "platform-tools.zip.part").exists()


def test_download_platform_tools_rejects_zip_path_traversal(tmp_path, monkeypatch):
    from h3vr2save.devices import adb

    payload = _zip_bytes([
        ("platform-tools/adb", "fake adb binary"),
        ("../../escape.txt", "not allowed"),
    ])
    monkeypatch.setattr(adb.urllib.request, "urlopen", lambda *a, **k: _FakeResponse(payload))
    try:
        adb.download_platform_tools(tmp_path, lambda *_: None)
    except ValueError as exc:
        assert "unsafe path" in str(exc)
    else:
        raise AssertionError("expected unsafe archive path to be rejected")
    assert not (tmp_path.parent / "escape.txt").exists()
    assert not (tmp_path / "platform-tools.zip.part").exists()


def _make_profile_folder(folder: Path, *, running=False):
    _profile_file(folder, "Economy", {
        "Money": 10, "Meat": 20, "Metal": 30, "Mustard": 40,
        "UnknownEconomyField": "preserve",
    })
    _profile_file(folder, "Experience", {"Experience": 1234})
    _profile_file(folder, "FacilityRunHistory", {"History": []})
    if running:
        _profile_file(folder, "FacilityRunInProgress", {"run": {"active": True}})


def test_save_to_folder_creates_backup_and_writes_only_edited_profile(tmp_path):
    from h3vr2save.model.fields import Economy, get_economy, set_economy
    from h3vr2save.service import save_to_folder

    folder = tmp_path / "Profile2"
    _make_profile_folder(folder)
    profile = Profile.load(folder)
    set_economy(profile, Economy(money=999, meat=20, metal=30, mustard=40))
    store = __import__("h3vr2save.backups.store", fromlist=["BackupStore"]).BackupStore(
        tmp_path / "backups"
    )

    result = save_to_folder(folder, profile, store)

    assert result.ok is True
    assert result.backup is not None
    assert result.backup.profile == 2
    assert get_economy(Profile.load(folder)).money == 999
    assert get_economy(Profile.load(result.backup.profile_dir)).money == 10
    assert Profile.load(folder).data("Economy")["UnknownEconomyField"] == "preserve"


def test_save_to_folder_refuses_active_run_without_changing_save(tmp_path):
    from h3vr2save.model.fields import Economy, set_economy
    from h3vr2save.service import GuardError, save_to_folder
    from h3vr2save.backups.store import BackupStore

    folder = tmp_path / "Profile1"
    _make_profile_folder(folder, running=True)
    profile = Profile.load(folder)
    set_economy(profile, Economy(money=777, meat=20, metal=30, mustard=40))

    try:
        save_to_folder(folder, profile, BackupStore(tmp_path / "backups"))
    except GuardError as exc:
        assert "run in progress" in str(exc).lower()
    else:
        raise AssertionError("expected active-run guard to refuse the write")

    assert Profile.load(folder).data("Economy")["Money"] == 10
    assert not (tmp_path / "backups").exists()



def test_saf_cache_replacement_removes_stale_files_and_keeps_new_files(tmp_path):
    from h3vr2save.devices.saf_cache import replace_cache_slot

    base = tmp_path / "Profile3" / "footlong.base"
    base.mkdir(parents=True)
    (base / "OldSave.json.gz").write_bytes(b"old")
    (base / "stale.json.gz").write_bytes(b"stale")

    result = replace_cache_slot(tmp_path, "Profile3", {"Economy.json.gz": b"new"})

    assert result == tmp_path / "Profile3"
    assert (result / "footlong.base" / "Economy.json.gz").read_bytes() == b"new"
    assert not (result / "footlong.base" / "stale.json.gz").exists()
    assert not (result / "footlong.base" / "OldSave.json.gz").exists()


def test_saf_cache_rejects_path_traversal_and_invalid_slot(tmp_path):
    from h3vr2save.devices.saf_cache import replace_cache_slot

    try:
        replace_cache_slot(tmp_path, "Profile1", {"../Economy.json.gz": b"bad"})
    except ValueError as exc:
        assert "Unsafe" in str(exc)
    else:
        raise AssertionError("expected unsafe filename to be rejected")

    try:
        replace_cache_slot(tmp_path, "../Profile1", {})
    except ValueError as exc:
        assert "Invalid profile slot" in str(exc)
    else:
        raise AssertionError("expected invalid profile slot to be rejected")



def test_restore_backup_preserves_current_profile_and_restores_saved_copy(tmp_path):
    from h3vr2save.backups.store import BackupStore
    from h3vr2save.model.fields import Economy, get_economy, set_economy
    from h3vr2save.service import restore

    target_root = tmp_path / "SaveData"
    target = target_root / "Profile2"
    _make_profile_folder(target)
    store = BackupStore(tmp_path / "backups")
    backup = store.create(
        target, source="folder", serial=None, game_version=None, profile=2
    )

    edited = Profile.load(target)
    set_economy(edited, Economy(money=777, meat=20, metal=30, mustard=40))
    from h3vr2save.service import save_to_folder
    assert save_to_folder(target, edited, store).ok
    assert get_economy(Profile.load(target)).money == 777

    result = restore(backup, target_root, 2, store)

    assert result.ok is True
    assert result.backup is not None
    assert get_economy(Profile.load(target)).money == 10
    assert get_economy(Profile.load(result.backup.profile_dir)).money == 777


def test_restore_backup_refuses_tampered_backup_without_touching_target(tmp_path):
    from h3vr2save.backups.store import BackupStore
    from h3vr2save.model.fields import Economy, get_economy
    from h3vr2save.service import GuardError, restore

    target_root = tmp_path / "SaveData"
    target = target_root / "Profile1"
    _make_profile_folder(target)
    store = BackupStore(tmp_path / "backups")
    backup = store.create(
        target, source="folder", serial=None, game_version=None, profile=1
    )
    (backup.profile_dir / SUBDIR / ("Economy" + SUFFIX)).write_bytes(b"tampered")

    try:
        restore(backup, target_root, 1, store)
    except GuardError as exc:
        assert "changed or is damaged" in str(exc)
    else:
        raise AssertionError("expected tampered backup to be rejected")

    assert get_economy(Profile.load(target)).money == 10



def test_profile_source_selection_ignores_stale_cache_not_in_active_roots(tmp_path):
    from h3vr2save.devices.save_sources import find_profile_folder

    stale = tmp_path / "stale-shizuku"
    fresh = tmp_path / "fresh-saf"
    for root in (stale, fresh):
        (root / "Profile1" / "footlong.base").mkdir(parents=True)

    assert find_profile_folder("Profile1", [fresh]) == fresh / "Profile1"
    assert find_profile_folder("Profile1", []) is None


def test_profile_source_selection_rejects_invalid_slot_names(tmp_path):
    from h3vr2save.devices.save_sources import find_profile_folder

    try:
        find_profile_folder("../Profile1", [tmp_path])
    except ValueError as exc:
        assert "Invalid profile slot" in str(exc)
    else:
        raise AssertionError("expected invalid profile slot to be rejected")



def test_inventory_and_store_edits_round_trip_through_profile_backup(tmp_path):
    from h3vr2save.backups.store import BackupStore
    from h3vr2save.model.fields import set_all_shop_prices
    from h3vr2save.model.inventory import list_inventory
    from h3vr2save.service import save_to_folder

    folder = tmp_path / "Profile4"
    _make_profile_folder(folder)
    _profile_file(folder, "Inventory", {
        "InventoryPages": [{"gridSize": [4, 3], "items": []}],
        "UnknownInventoryField": "keep",
    })
    _profile_file(folder, "Stores", {
        "storeStates": {
            "VendorA": {"boxes": [{"id": "a", "price": 15}, {"id": "b", "other": True}]},
            "VendorB": {"boxes": [{"id": "c", "price": 90}]},
        },
        "UnknownStoreField": "keep",
    })

    profile = Profile.load(folder)
    item = make_item("test/weapon", (2, 1))
    page, position = add_item(profile, item, rng=random.Random(5))
    changed_prices = set_all_shop_prices(profile, 1)
    store = BackupStore(tmp_path / "backups")

    result = save_to_folder(folder, profile, store)

    assert (page, position) == (0, (0, 0))
    assert changed_prices == 2
    assert result.ok is True
    assert result.backup is not None
    saved = Profile.load(folder)
    assert len(list_inventory(saved, Catalog("v", [item], [], {}))) == 1
    assert saved.data("Inventory")["UnknownInventoryField"] == "keep"
    stores = saved.data("Stores")
    assert stores["storeStates"]["VendorA"]["boxes"][0]["price"] == 1
    assert stores["storeStates"]["VendorA"]["boxes"][1]["other"] is True
    assert stores["storeStates"]["VendorB"]["boxes"][0]["price"] == 1
    assert stores["UnknownStoreField"] == "keep"
    backup = Profile.load(result.backup.profile_dir)
    assert backup.data("Stores")["storeStates"]["VendorA"]["boxes"][0]["price"] == 15
    assert list_inventory(backup, Catalog("v", [item], [], {})) == []


def test_set_all_shop_prices_rejects_negative_price():
    from h3vr2save.model.fields import set_all_shop_prices

    profile = FakeProfile({"Stores": {"storeStates": {}}})
    try:
        set_all_shop_prices(profile, -1)
    except ValueError as exc:
        assert "0 or greater" in str(exc)
    else:
        raise AssertionError("expected negative shop price to be rejected")



def test_saf_cache_prune_removes_profiles_missing_from_latest_sync(tmp_path):
    from h3vr2save.devices.saf_cache import prune_cache_slots

    for slot in ("Profile0", "Profile1", "unrelated"):
        (tmp_path / slot / "footlong.base").mkdir(parents=True)

    removed = prune_cache_slots(tmp_path, {"Profile0"})

    assert removed == ["Profile1"]
    assert (tmp_path / "Profile0" / "footlong.base").is_dir()
    assert not (tmp_path / "Profile1").exists()
    assert (tmp_path / "unrelated" / "footlong.base").is_dir()


def test_saf_cache_prune_rejects_invalid_active_slot(tmp_path):
    from h3vr2save.devices.saf_cache import prune_cache_slots

    try:
        prune_cache_slots(tmp_path, {"../Profile1"})
    except ValueError as exc:
        assert "Invalid active profile slot" in str(exc)
    else:
        raise AssertionError("expected invalid active profile slot to be rejected")


def test_discover_profile_slots_finds_all_numeric_profiles_and_sorts(tmp_path):
    from h3vr2save.devices.save_sources import discover_profile_slots

    for slot in ("Profile12", "Profile2", "Profile0", "Profile4"):
        (tmp_path / slot / "footlong.base").mkdir(parents=True)
    (tmp_path / "Profile7").mkdir()
    (tmp_path / "ProfileNope" / "footlong.base").mkdir(parents=True)
    assert discover_profile_slots([tmp_path]) == [
        "Profile0", "Profile2", "Profile4", "Profile12"
    ]


def test_discover_profile_slots_ignores_missing_roots(tmp_path):
    from h3vr2save.devices.save_sources import discover_profile_slots

    root = tmp_path / "saves"
    (root / "Profile3" / "footlong.base").mkdir(parents=True)
    assert discover_profile_slots([root, tmp_path / "missing"]) == ["Profile3"]


def test_shizuku_push_script_uses_staging_and_refuses_running_game(monkeypatch, tmp_path):
    import importlib
    import types

    kivy = types.ModuleType("kivy")
    utils = types.ModuleType("kivy.utils")
    utils.platform = "linux"
    monkeypatch.setitem(sys.modules, "kivy", kivy)
    monkeypatch.setitem(sys.modules, "kivy.utils", utils)
    sys.modules.pop("shizuku_sync", None)
    module = importlib.import_module("shizuku_sync")

    script = module._push_script("Profile12", tmp_path / "cache slot" / "footlong.base")
    assert "H3VR2_RUNNING" in script
    assert "pidof com.rustltd.h3vr2" in script
    assert "h3vr2save_new" in script
    assert "h3vr2save_old" in script
    assert "ORPHANED_OLD" in script
    assert "exit 22" in script
    assert "cp -R" in script
    assert "cache slot" in script
    with pytest.raises(ValueError):
        module._push_script("Profile1; rm -rf /", tmp_path)


def test_shizuku_push_script_restores_previous_profile_on_failed_swap(monkeypatch, tmp_path):
    import importlib
    import types

    kivy = types.ModuleType("kivy")
    utils = types.ModuleType("kivy.utils")
    utils.platform = "linux"
    monkeypatch.setitem(sys.modules, "kivy", kivy)
    monkeypatch.setitem(sys.modules, "kivy.utils", utils)
    sys.modules.pop("shizuku_sync", None)
    module = importlib.import_module("shizuku_sync")

    script = module._push_script("Profile0", tmp_path / "slot")
    assert "mv" in script
    assert "exit 21" in script
    assert "mv /sdcard/Android/data/com.rustltd.h3vr2/files/SaveData/.Profile0.h3vr2save_old /sdcard/Android/data/com.rustltd.h3vr2/files/SaveData/Profile0" in script


def test_saf_profile_slot_inference_preserves_selected_profile(monkeypatch):
    import importlib
    import types

    kivy = types.ModuleType("kivy")
    utils = types.ModuleType("kivy.utils")
    utils.platform = "linux"
    monkeypatch.setitem(sys.modules, "kivy", kivy)
    monkeypatch.setitem(sys.modules, "kivy.utils", utils)
    sys.modules.pop("quest_saf", None)
    module = importlib.import_module("quest_saf")

    assert module._slot_for_document_name("Profile12") == "Profile12"
    assert module._slot_for_document_name("footlong.base", "Profile12") == "Profile12"
    assert module._slot_for_document_name("Profile3", "Profile12") == "Profile3"
    assert module._slot_for_document_name("SaveData") is None


def test_inventory_add_refuses_out_of_bounds_saved_items():
    from h3vr2save.model.inventory import UnreadableInventoryError

    profile = FakeProfile({"Inventory": {"InventoryPages": [
        {"gridSize": [4, 3], "items": [
            {"rectMin": [3, 0], "rectSize": [2, 1]}
        ]}
    ]}})
    with pytest.raises(UnreadableInventoryError, match="bounds are invalid"):
        add_item(profile, make_item("test/new", (1, 1)), rng=random.Random(1))


def test_inventory_add_refuses_overlapping_saved_items():
    from h3vr2save.model.inventory import UnreadableInventoryError

    profile = FakeProfile({"Inventory": {"InventoryPages": [
        {"gridSize": [4, 3], "items": [
            {"rectMin": [0, 0], "rectSize": [2, 1]},
            {"rectMin": [1, 0], "rectSize": [2, 1]},
        ]}
    ]}})
    with pytest.raises(UnreadableInventoryError, match="overlap"):
        add_item(profile, make_item("test/new", (1, 1)), rng=random.Random(1))


def _load_shizuku_module_for_test(monkeypatch):
    import importlib
    import types

    kivy = types.ModuleType("kivy")
    utils = types.ModuleType("kivy.utils")
    utils.platform = "linux"
    monkeypatch.setitem(sys.modules, "kivy", kivy)
    monkeypatch.setitem(sys.modules, "kivy.utils", utils)
    sys.modules.pop("shizuku_sync", None)
    return importlib.import_module("shizuku_sync")


def test_shizuku_staged_script_replaces_whole_profile(tmp_path, monkeypatch):
    import subprocess

    module = _load_shizuku_module_for_test(monkeypatch)
    save_root = tmp_path / "QuestSaveData"
    module.QUEST_SAVE_DIR = str(save_root)
    target = save_root / "Profile5"
    (target / "footlong.base").mkdir(parents=True)
    (target / "footlong.base" / "obsolete.json.gz").write_bytes(b"old")
    local = tmp_path / "cache" / "footlong.base"
    local.mkdir(parents=True)
    (local / "Economy.json.gz").write_bytes(b"new")

    result = subprocess.run(
        ["sh", "-c", module._push_script("Profile5", local)],
        capture_output=True, text=True, check=False,
    )

    assert result.returncode == 0, result.stderr
    assert (target / "footlong.base" / "Economy.json.gz").read_bytes() == b"new"
    assert not (target / "footlong.base" / "obsolete.json.gz").exists()
    assert not (save_root / ".Profile5.h3vr2save_old").exists()


def test_shizuku_staged_script_refuses_to_overwrite_orphan_recovery_folder(tmp_path, monkeypatch):
    import subprocess

    module = _load_shizuku_module_for_test(monkeypatch)
    save_root = tmp_path / "QuestSaveData"
    module.QUEST_SAVE_DIR = str(save_root)
    target = save_root / "Profile5"
    (target / "footlong.base").mkdir(parents=True)
    (target / "footlong.base" / "keep.json.gz").write_bytes(b"keep")
    orphan = save_root / ".Profile5.h3vr2save_old"
    (orphan / "footlong.base").mkdir(parents=True)
    (orphan / "footlong.base" / "recover.json.gz").write_bytes(b"recover")
    local = tmp_path / "cache" / "footlong.base"
    local.mkdir(parents=True)
    (local / "Economy.json.gz").write_bytes(b"new")

    result = subprocess.run(
        ["sh", "-c", module._push_script("Profile5", local)],
        capture_output=True, text=True, check=False,
    )

    assert result.returncode == 22
    assert (target / "footlong.base" / "keep.json.gz").read_bytes() == b"keep"
    assert (orphan / "footlong.base" / "recover.json.gz").read_bytes() == b"recover"


def test_shizuku_staged_script_refuses_when_game_process_is_detected(tmp_path, monkeypatch):
    import os
    import subprocess

    module = _load_shizuku_module_for_test(monkeypatch)
    save_root = tmp_path / "QuestSaveData"
    module.QUEST_SAVE_DIR = str(save_root)
    target = save_root / "Profile5"
    (target / "footlong.base").mkdir(parents=True)
    (target / "footlong.base" / "keep.json.gz").write_bytes(b"keep")
    local = tmp_path / "cache" / "footlong.base"
    local.mkdir(parents=True)
    (local / "Economy.json.gz").write_bytes(b"new")
    fake_bin = tmp_path / "bin"
    fake_bin.mkdir()
    pidof = fake_bin / "pidof"
    pidof.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    pidof.chmod(0o755)
    env = dict(os.environ)
    env["PATH"] = str(fake_bin) + os.pathsep + env.get("PATH", "")

    result = subprocess.run(
        ["sh", "-c", module._push_script("Profile5", local)],
        capture_output=True, text=True, check=False, env=env,
    )

    assert result.returncode == 20
    assert (target / "footlong.base" / "keep.json.gz").read_bytes() == b"keep"
    assert not (target / "footlong.base" / "Economy.json.gz").exists()


def test_inventory_add_skips_intentionally_unopened_pages():
    from h3vr2save.model.inventory import NoRoomError

    profile = FakeProfile({"Inventory": {"InventoryPages": [
        {"gridSize": [0, 0], "items": []},
        {"gridSize": [1, 1], "items": [
            {"rectMin": [0, 0], "rectSize": [1, 1]}
        ]},
    ]}})
    with pytest.raises(NoRoomError):
        add_item(profile, make_item("test/new", (1, 1)), rng=random.Random(1))


def test_inventory_can_add_rejects_invalid_catalog_geometry():
    from dataclasses import replace
    from h3vr2save.model.inventory import can_add

    item = make_item()
    assert can_add(item)
    assert not can_add(replace(item, footprint=(0, 1)))
    assert not can_add(replace(item, footprint=(True, 1)))
    assert not can_add(replace(item, footprint=(1.5, 1)))
    assert not can_add(replace(item, bounds_center=(0.0, float("nan"), 0.0)))


def _dirty_two_profile_sections(tmp_path):
    _profile_file(tmp_path, "Economy", {"Money": 10})
    _profile_file(tmp_path, "Inventory", {"InventoryPages": []})
    profile = Profile.load(tmp_path)
    economy = profile.data("Economy")
    economy["Money"] = 20
    profile.set_data("Economy", economy)
    inventory = profile.data("Inventory")
    inventory["InventoryPages"].append({"gridSize": [1, 1], "items": []})
    profile.set_data("Inventory", inventory)
    return profile


def test_profile_write_rolls_back_earlier_replacements_after_later_failure(tmp_path, monkeypatch):
    import os
    from h3vr2save.model import profile as profile_module

    profile = _dirty_two_profile_sections(tmp_path)
    base = tmp_path / SUBDIR
    before = {p.name: p.read_bytes() for p in base.glob("*.json.gz")}
    real_replace = os.replace
    calls = 0

    def fail_second_replace(source, destination):
        nonlocal calls
        calls += 1
        if calls == 2:
            raise OSError("simulated second-file failure")
        return real_replace(source, destination)

    monkeypatch.setattr(profile_module.os, "replace", fail_second_replace)
    with pytest.raises(OSError, match="simulated second-file failure"):
        profile.write(tmp_path)

    assert {p.name: p.read_bytes() for p in base.glob("*.json.gz")} == before
    assert profile.dirty() == {"Economy", "Inventory"}


def test_profile_write_reports_incomplete_rollback(tmp_path, monkeypatch):
    import os
    from h3vr2save.model import profile as profile_module

    profile = _dirty_two_profile_sections(tmp_path)
    real_replace = os.replace
    calls = 0

    def fail_write_and_rollback(source, destination):
        nonlocal calls
        calls += 1
        if calls in (2, 3):
            raise OSError(f"simulated failure {calls}")
        return real_replace(source, destination)

    monkeypatch.setattr(profile_module.os, "replace", fail_write_and_rollback)
    with pytest.raises(OSError, match="rollback was incomplete"):
        profile.write(tmp_path)
