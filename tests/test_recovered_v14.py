from __future__ import annotations

import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "recovered" / "v1.4" / "source"
sys.path.insert(0, str(ROOT))

from h3vr2save.catalog import Catalog, CatalogItem, _item
from h3vr2save.model.inventory import NoRoomError, add_item, list_inventory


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
