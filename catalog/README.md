# Stash catalog

The v1.4 APK's newest embedded snapshot is `20261203O` (751 total entries; 727 marked storable). The catalog fields include stable item IDs, display names, kinds, folder paths, spawnable/storable flags, and storage footprints.

## Generate the complete catalog

Place the supplied `H3VR2-SaveEditor-v1.4.apk` in the repository root or another accessible path, then run:

```sh
python tools/extract_catalog.py H3VR2-SaveEditor-v1.4.apk --out catalog/items.json
```

The extractor writes all storable entries (727 in the supplied snapshot) and folder labels. Use `--include-non-storable` to retain non-storable entries too.

`sample.json` is a small verified sample used by the browser prototype when the complete generated catalog is not present. The UI's “Add to stash” action currently creates a review list only; actual save mutation is blocked until the exact stash structure is confirmed from a real save.
