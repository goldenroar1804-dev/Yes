import json
from pathlib import Path

import pytest

from h3vr2save.core import (
    InvalidSaveError, create_backup, discover_profiles, edit_save, load_save,
    update_numeric_field,
)


def test_load_and_preserve_unknown_fields(tmp_path: Path):
    path = tmp_path / "Economy.json"
    path.write_text(json.dumps({"cash": 50, "futureField": {"x": 1}}))
    def change(data):
        update_numeric_field(data, "cash", 900, minimum=0)
    backup = edit_save(path, change)
    assert backup.exists()
    result = json.loads(path.read_text())
    assert result["cash"] == 900
    assert result["futureField"] == {"x": 1}


def test_reject_non_object_root(tmp_path: Path):
    path = tmp_path / "bad.json"
    path.write_text("[1, 2, 3]")
    with pytest.raises(InvalidSaveError):
        load_save(path)


def test_profile_discovery(tmp_path: Path):
    (tmp_path / "profile1").mkdir()
    (tmp_path / "profile10").mkdir()
    (tmp_path / "not-a-profile").mkdir()
    assert [p.name for p in discover_profiles(tmp_path)] == ["profile1", "profile10"]
