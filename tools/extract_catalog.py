#!/usr/bin/env python3
"""Extract the newest embedded H3VR2 item catalog from Save Editor v1.4 APK.

Usage:
  python tools/extract_catalog.py H3VR2-SaveEditor-v1.4.apk --out catalog/items.json

The APK is treated as an input archive; it is never modified.
"""
from __future__ import annotations
import argparse
import io
import json
import tarfile
import zipfile
from pathlib import Path

CATALOG_MEMBERS = (
    "catalog/20261203O.json",
    "catalog/catalog/20261203O.json",
    "catalog/20261203K.json",
    "catalog/catalog/20261203K.json",
)

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("apk", type=Path)
    parser.add_argument("--out", type=Path, default=Path("catalog/items.json"))
    parser.add_argument("--include-non-storable", action="store_true")
    args = parser.parse_args()

    with zipfile.ZipFile(args.apk) as apk:
        payload = apk.read("assets/private.tar")
    with tarfile.open(fileobj=io.BytesIO(payload), mode="r:") as archive:
        member = None
        for name in CATALOG_MEMBERS:
            try:
                member = archive.getmember(name)
                break
            except KeyError:
                continue
        if member is None:
            raise SystemExit("No supported catalog snapshot found in APK.")
        stream = archive.extractfile(member)
        if stream is None:
            raise SystemExit("Catalog entry could not be read.")
        catalog = json.load(stream)

    items = catalog.get("items", [])
    if not args.include_non_storable:
        items = [item for item in items if item.get("storable", False)]
    items.sort(key=lambda item: (item.get("kind", ""), item.get("name", "").casefold()))
    result = {
        "sourceGameVersion": catalog.get("gameVersion"),
        "sourceSnapshot": Path(member.name).name,
        "itemCount": len(items),
        "folderLabels": catalog.get("folderLabels", {}),
        "items": items,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n",
                        encoding="utf-8")
    print(f"Wrote {len(items)} storable catalog entries to {args.out}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
