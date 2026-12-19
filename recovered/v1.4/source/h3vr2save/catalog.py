from __future__ import annotations
import json
import re
from dataclasses import dataclass
from pathlib import Path
ITEMS = ''
NO_FOLDER = '(No folder)'

@dataclass
class CatalogItem:
    id: 'str'
    name: 'str'
    kind: 'str'
    folders: 'list[str]'
    hidden: 'bool'
    footprint: 'tuple[int, int] | None'
    spawnable: 'bool'
    storable: 'bool'
    bounds_center: 'tuple[float, float, float] | None'

@dataclass
class CatalogFlag:
    key: 'str'
    group: 'str'
    min: 'int | None'
    max: 'int | None'
    initial: 'int | None'
    label: 'str'

def _last_segment(ref_id: 'str') -> 'str':
    return ref_id.rstrip('/').rsplit('/', 1)[-1]

def _item(d: 'dict') -> 'CatalogItem':
    fp, bc = d.get('footprint'), d.get('boundsCenter')
    return CatalogItem(id=d['id'], name=d.get('name') or _last_segment(d['id']), kind=d.get('kind', 'other'), folders=list(d.get('folders', [])), hidden=bool(d.get('hidden', False)), footprint=tuple(fp) if fp is not None else None, spawnable=bool(d.get('spawnable', False)), storable=bool(d.get('storable', False)), bounds_center=tuple(bc) if bc is not None else None)

def _flag(d: 'dict') -> 'CatalogFlag':
    return CatalogFlag(key=d['key'], group=d['group'], min=d.get('min'), max=d.get('max'), initial=d.get('initial'), label=d['label'])

class Catalog:
    def __init__(self, game_version: 'str', items: 'list[CatalogItem]', flags: 'list[CatalogFlag]', folder_labels: 'dict[str, str]'):
        self.game_version = game_version
        self.items = items
        self.flags = flags
        self.folder_labels = folder_labels
        self._by_id = {i.id: i for i in items}

    @classmethod
    def load(cls, path: 'str | Path') -> 'Catalog':
        d = json.loads(Path(path).read_text(encoding='utf-8'))
        return cls(game_version=d['gameVersion'], items=[_item(i) for i in d['items']], flags=[_flag(f) for f in d.get('flags', [])], folder_labels=dict(d.get('folderLabels', {})))

    def by_id(self, item_id: 'str') -> 'CatalogItem | None':
        return self._by_id.get(item_id)

    def name_for(self, item_id: 'str') -> 'str':
        item = self._by_id.get(item_id)
        if item is not None:
            return item.name
        return f'{_last_segment(item_id)} (unknown)'

    def folder_label(self, path: 'str') -> 'str':
        return self.folder_labels.get(path) or _last_segment(path)

    def tree(self, spawnable_only: 'bool', show_hidden: 'bool') -> 'dict[str, dict | list[CatalogItem]]':
        root = {}
        for item in self.items:
            if spawnable_only:
                if not item.spawnable:
                    continue
            if item.hidden:
                if not show_hidden:
                    continue
            paths = {tuple((s for s in path.split('/') if s)) or (NO_FOLDER,) for path in item.folders} or {(NO_FOLDER,)}
            for segs in sorted(paths):
                node = root
                for seg in segs:
                    node = node.setdefault(seg, {})
                node.setdefault(ITEMS, []).append(item)
            continue
        return root

    def search(self, text: 'str') -> 'list[CatalogItem]':
        needle = text.casefold()
        return [i for i in self.items if needle in i.name.casefold() or needle in i.id.casefold()]


_CATALOG_NAME = re.compile('^\\d{8}[A-Z]?\\.json$')

def pick_catalog(folder: 'str | Path', game_version: 'str | None') -> 'Path':
    files = sorted((p for p in Path(folder).glob('*.json') if _CATALOG_NAME.match(p.name)), key=(lambda p: p.stem))
    if not files:
        raise FileNotFoundError(f'no catalog in {folder}')
    for f in files:
        if f.stem == game_version:
            return f
    return files[-1]

