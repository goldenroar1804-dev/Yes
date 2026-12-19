"""Safe, atomic cache replacement for SAF-imported Quest profiles."""
from pathlib import Path
import re
import shutil
import tempfile


_PROFILE = re.compile(r"^Profile[0-9]+$")
_SAVE_FILE = re.compile(r"^[^/\\]+\.json\.gz$")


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



def prune_cache_slots(cache_root: Path, active_slots) -> list[str]:
    """Remove old Profile<N> cache directories absent from the latest complete sync."""
    if not isinstance(active_slots, (set, list, tuple)):
        raise TypeError("active_slots must be a set, list, or tuple")
    active = set()
    for slot in active_slots:
        if not isinstance(slot, str) or not _PROFILE.fullmatch(slot):
            raise ValueError(f"Invalid active profile slot: {slot!r}")
        active.add(slot)

    root = Path(cache_root)
    if not root.is_dir():
        return []
    removed = []
    for child in root.iterdir():
        if not _PROFILE.fullmatch(child.name) or child.name in active:
            continue
        if child.is_symlink():
            raise OSError(f"refusing to prune linked profile cache: {child}")
        if child.is_dir():
            shutil.rmtree(child)
            removed.append(child.name)
    return sorted(removed)
