"""Safe, atomic cache replacement for SAF-imported Quest profiles."""
from pathlib import Path
import re
import shutil
import tempfile


_PROFILE = re.compile(r"^Profile[0-9]+$")
_SAVE_FILE = re.compile(r"^[^/\\\\]+\\.json\\.gz$")


def replace_cache_slot(cache_root: Path, slot: str, files: dict[str, bytes]) -> Path:
    """Replace one cached profile as a unit; stale files cannot survive a sync."""
    if not isinstance(slot, str) or not _PROFILE.fullmatch(slot):
        raise ValueError(f"Invalid profile slot: {slot!r}")
    if not isinstance(files, dict):
        raise TypeError("files must be a mapping of save filenames to bytes")
    for name, payload in files.items():
        if not isinstance(name, str) or not _SAVE_FILE.fullmatch(name) or name in {".", ".."}:
            raise ValueError(f"Unsafe save filename: {name!r}")
        if not isinstance(payload, bytes):
            raise TypeError(f"Save payload for {name!r} must be bytes")

    root = Path(cache_root)
    root.mkdir(parents=True, exist_ok=True)
    destination = root / slot
    stage = Path(tempfile.mkdtemp(prefix=f".{slot}-stage-", dir=root))
    previous = root / f".{slot}-previous"
    try:
        base = stage / "footlong.base"
        base.mkdir()
        for name, payload in files.items():
            (base / name).write_bytes(payload)

        if previous.exists():
            shutil.rmtree(previous)
        if destination.exists():
            destination.replace(previous)
        try:
            stage.replace(destination)
        except BaseException:
            if previous.exists() and not destination.exists():
                previous.replace(destination)
            raise
        if previous.exists():
            shutil.rmtree(previous)
        return destination
    finally:
        if stage.exists():
            shutil.rmtree(stage, ignore_errors=True)
