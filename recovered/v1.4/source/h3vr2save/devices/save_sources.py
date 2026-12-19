"""Select a profile only from save sources confirmed during the latest scan."""
from pathlib import Path
import re

_PROFILE_SLOT = re.compile(r"^Profile[0-9]+$")


def find_profile_folder(slot: str, roots) -> Path | None:
    if not isinstance(slot, str) or not _PROFILE_SLOT.fullmatch(slot):
        raise ValueError(f"Invalid profile slot: {slot!r}")
    for root in roots:
        folder = Path(root) / slot
        if folder.is_dir() and (folder / "footlong.base").is_dir():
            return folder
    return None


def discover_profile_slots(roots) -> list[str]:
    """Return existing Profile<N> save slots from successfully scanned roots."""
    found = set()
    for root in roots:
        try:
            children = Path(root).iterdir()
        except OSError:
            continue
        for child in children:
            if not _PROFILE_SLOT.fullmatch(child.name):
                continue
            try:
                if child.is_dir() and (child / "footlong.base").is_dir():
                    found.add(child.name)
            except OSError:
                continue
    return sorted(found, key=lambda name: int(name.removeprefix("Profile")))
