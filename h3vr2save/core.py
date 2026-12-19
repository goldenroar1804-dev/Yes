"""Safe JSON save editing primitives for the H3VR2 Save Editor port.

This module deliberately preserves unknown keys and writes through a verified
backup plus an atomic replace. Game-specific field names should be confirmed
against clean v1.4 fixtures before adding higher-level editors.
"""
from __future__ import annotations

import json
import os
import shutil
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable


class SaveError(Exception):
    """Base error for save operations."""


class InvalidSaveError(SaveError):
    """Raised when a save cannot be parsed or has an unexpected structure."""


@dataclass(frozen=True)
class SaveDocument:
    path: Path
    data: dict[str, Any]
    modified_ns: int


def load_save(path: str | Path) -> SaveDocument:
    target = Path(path)
    try:
        raw = target.read_text(encoding="utf-8-sig")
        data = json.loads(raw)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise InvalidSaveError(f"Cannot read save JSON: {target}") from exc
    if not isinstance(data, dict):
        raise InvalidSaveError("Expected the save root to be a JSON object.")
    return SaveDocument(target, data, target.stat().st_mtime_ns)


def discover_profiles(root: str | Path) -> list[Path]:
    """Find profile-like directories without assuming a fixed save-slot number."""
    base = Path(root)
    if not base.exists() or not base.is_dir():
        return []
    candidates = []
    for child in base.iterdir():
        if child.is_dir() and child.name.lower().startswith("profile"):
            candidates.append(child)
    return sorted(candidates, key=lambda p: p.name.casefold())


def create_backup(path: str | Path, backup_dir: str | Path | None = None) -> Path:
    source = Path(path)
    if not source.is_file():
        raise SaveError(f"Save file does not exist: {source}")
    destination_dir = Path(backup_dir) if backup_dir else source.parent / "backups"
    destination_dir.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    destination = destination_dir / f"{source.name}.{stamp}.bak"
    counter = 1
    while destination.exists():
        destination = destination_dir / f"{source.name}.{stamp}-{counter}.bak"
        counter += 1
    shutil.copy2(source, destination)
    if destination.stat().st_size != source.stat().st_size:
        destination.unlink(missing_ok=True)
        raise SaveError("Backup verification failed: copied size does not match.")
    return destination


def atomic_write_json(path: str | Path, data: dict[str, Any]) -> None:
    target = Path(path)
    if not isinstance(data, dict):
        raise InvalidSaveError("Save root must remain a JSON object.")
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=f".{target.name}.", suffix=".tmp",
                                     dir=str(target.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            json.dump(data, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        # Re-open and parse the temporary file before replacing the original.
        with open(temp_name, "r", encoding="utf-8") as stream:
            check = json.load(stream)
        if not isinstance(check, dict):
            raise InvalidSaveError("Temporary save failed root-object validation.")
        os.replace(temp_name, target)
    except Exception:
        try:
            os.unlink(temp_name)
        except FileNotFoundError:
            pass
        raise


def edit_save(path: str | Path, mutator: Callable[[dict[str, Any]], None],
              backup_dir: str | Path | None = None) -> Path:
    """Back up, mutate a fresh in-memory document, validate, and atomically save."""
    document = load_save(path)
    backup = create_backup(document.path, backup_dir)
    updated = document.data
    mutator(updated)
    if not isinstance(updated, dict):
        raise InvalidSaveError("Editor callback changed the save root type.")
    atomic_write_json(document.path, updated)
    return backup


def set_existing_or_new(data: dict[str, Any], key: str, value: Any) -> None:
    """Set a top-level key while leaving every unrelated field untouched."""
    if not key or not isinstance(key, str):
        raise ValueError("A non-empty field name is required.")
    data[key] = value


def update_numeric_field(data: dict[str, Any], key: str, value: int | float,
                         minimum: int | float | None = None,
                         maximum: int | float | None = None) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("Value must be a number.")
    if minimum is not None and value < minimum:
        raise ValueError(f"Value must be at least {minimum}.")
    if maximum is not None and value > maximum:
        raise ValueError(f"Value must be no more than {maximum}.")
    data[key] = value
