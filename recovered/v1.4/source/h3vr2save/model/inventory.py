from __future__ import annotations
import math
import random
from dataclasses import dataclass, field
from ..catalog import Catalog, CatalogItem
from .profile import Profile
NAME = 'Inventory'
CELL = 0.1
IDENTITY = [0.0, 0.0, 0.0, 1.0]
ADDABLE_KINDS: 'set[str]' = {'ammo', 'other', 'capsule', 'firearm', 'keycard', 'magazine', 'wearable', 'attachment'}

class NoRoomError(Exception):
    pass

class UnreadableInventoryError(ValueError):
    pass

@dataclass
class InvEntry:
    item_id: 'str'
    name: 'str'
    page: 'int'
    rect_min: 'tuple[int, int]'
    rect_size: 'tuple[int, int]'
    children: 'list[InvEntry]' = field(default_factory=list)
    placed: 'bool' = True

def _pair(v) -> 'tuple[int, int] | None':
    if isinstance(v, (list, tuple)) and len(v) == 2:
        if all((isinstance(x, int) and not isinstance(x, bool) for x in v)):
            return v[0], v[1]

def _list(v) -> 'list':
    if isinstance(v, list):
        return v
    return []

def inventory_pages(p: 'Profile') -> 'list':
    if NAME not in p.names():
        return []
    data = p.data(NAME)
    return _list(data.get('InventoryPages') if isinstance(data, dict) else None)

def grid_size(page) -> 'tuple[int, int]':
    g = _pair(page.get('gridSize')) if isinstance(page, dict) else None
    if g is not None and g[0] >= 0 and g[1] >= 0:
        return g
    return (0, 0)

def is_unopened_page(page) -> 'bool':
    return isinstance(page, dict) and _pair(page.get('gridSize')) == (0, 0) and page.get('items') == []

def page_items(page) -> 'list':
    if isinstance(page, dict):
        return _list(page.get('items'))
    return []

def _entry(cat: 'Catalog', objects, page: 'int', rect_min, rect_size, placed: 'bool'=True) -> 'InvEntry | None':
    objects = [o for o in _list(objects) if isinstance(o, dict)]
    if not objects:
        return
    item_id = objects[0].get('ItemDef', '')
    item_id = item_id if isinstance(item_id, str) else ''
    return InvEntry(item_id=item_id, name=cat.name_for(item_id), page=page, rect_min=tuple(rect_min), rect_size=tuple(rect_size), children=_children(cat, objects, page), placed=placed)

def _from_wrapper(cat: 'Catalog', wrapper: 'dict', page: 'int') -> 'InvEntry | None':
    contents = wrapper.get('contents')
    contents = contents if isinstance(contents, dict) else {}
    rect_min, rect_size = _pair(wrapper.get('rectMin')), _pair(wrapper.get('rectSize'))
    if rect_min is None or rect_size is None:
        return _entry(cat, contents.get('Objects'), page, (0, 0), (0, 0), placed=False)
    return _entry(cat, contents.get('Objects'), page, rect_min, rect_size)

def _children(cat: 'Catalog', objects: 'list', page: 'int') -> 'list[InvEntry]':
    out = []
    for obj in objects:
        for comp in _list(obj.get('Components')):
            state = comp.get('State') if isinstance(comp, dict) else None
            if not isinstance(state, dict):
                continue
            for wrapper in _list(state.get('items')):
                if isinstance(wrapper, dict):
                    if (e := _from_wrapper(cat, wrapper, page)):
                        out.append(e)
            contents = state.get('contents')
            if not isinstance(contents, dict):
                continue
            if not (e := _entry(cat, contents.get('Objects'), page, (0, 0), (0, 0))):
                continue
            out.append(e)
            continue
        continue
    return out

def list_inventory(p: 'Profile', cat: 'Catalog') -> 'list[InvEntry]':
    entries = []
    for page, pg in enumerate(inventory_pages(p)):
        for wrapper in page_items(pg):
            if isinstance(wrapper, dict):
                if (e := _from_wrapper(cat, wrapper, page)):
                    entries.append(e)
    return entries

def can_add(item: 'CatalogItem') -> 'bool':
    footprint = item.footprint
    if not item.storable or item.kind not in ADDABLE_KINDS:
        return False
    if not isinstance(footprint, (list, tuple)) or len(footprint) != 2:
        return False
    if any(isinstance(v, bool) or not isinstance(v, int) or v <= 0 for v in footprint):
        return False
    center = item.bounds_center
    if center is not None:
        if not isinstance(center, (list, tuple)) or len(center) != 3:
            return False
        if any(
            isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v)
            for v in center
        ):
            return False
    return True

def _first_fit(pg, w: 'int', h: 'int') -> 'tuple[int, int] | None':
    grid = _pair(pg.get('gridSize')) if isinstance(pg, dict) else None
    items = pg.get('items') if isinstance(pg, dict) else None
    if grid is None or not isinstance(items, list):
        raise UnreadableInventoryError('the page cannot be read')
    gw, gh = grid
    if gw <= 0 or gh <= 0:
        raise UnreadableInventoryError('the page has an invalid grid size')
    taken = set()
    for it in items:
        rect_min = _pair(it.get('rectMin')) if isinstance(it, dict) else None
        rect_size = _pair(it.get('rectSize')) if isinstance(it, dict) else None
        if rect_min is None or rect_size is None:
            raise UnreadableInventoryError("an item's place cannot be read")
        (x0, y0), (rw, rh) = rect_min, rect_size
        if rw <= 0 or rh <= 0 or x0 < 0 or y0 < 0 or x0 + rw > gw or y0 + rh > gh:
            raise UnreadableInventoryError("an item's saved grid bounds are invalid")
        cells = {(x, y) for x in range(x0, x0 + rw) for y in range(y0, y0 + rh)}
        if taken.intersection(cells):
            raise UnreadableInventoryError("two saved items overlap on the grid")
        taken.update(cells)
    for y in range(gh - h + 1):
        for x in range(gw - w + 1):
            if not all(((x + i, y + j) not in taken for i in range(w) for j in range(h))):
                continue
            return x, y

def _position(grid: 'list', rect_min: 'tuple[int, int]', size: 'tuple[int, int]', bounds_center) -> 'list[float]':
    cx = CELL * (rect_min[0] + size[0] / 2 - grid[0] / 2)
    cy = CELL * (rect_min[1] + size[1] / 2 - grid[1] / 2)
    bx, by, bz = bounds_center if bounds_center is not None else (0.0, 0.0, 0.0)
    return [float(cx - bx), float(cy - by), float(0.0 - bz)]

def add_item(p: 'Profile', item: 'CatalogItem', page: 'int | None'=None, *, rng: 'random.Random | None'=None) -> 'tuple[int, tuple[int, int]]':
    if not can_add(item):
        raise ValueError(f'{item.id} ({item.kind}) cannot be added to the inventory')
    data = p.data(NAME)
    pages = data.get('InventoryPages') if isinstance(data, dict) else None
    if not isinstance(pages, list):
        raise UnreadableInventoryError('The storage data in this save cannot be read, so nothing can be added to it.')
    if page is not None:
        if not 0 <= page < len(pages):
            raise IndexError(f'no inventory page {page}')
    w, h = (int(v) for v in item.footprint)
    unreadable = []
    for n in [page] if page is not None else range(len(pages)):
        pg = pages[n]
        if is_unopened_page(pg):
            continue
        try:
            spot = _first_fit(pg, w, h)
        except UnreadableInventoryError as err:
            unreadable.append((n, str(err)))
            continue
        if spot is None:
            continue
        rng = rng or random.Random()
        pg['items'].append({'contents': {'Objects': [{'ItemDef': item.id, 'Transform': {'Position': [0.0, 0.0, 0.0], 'Rotation': list(IDENTITY)}, 'InstanceSeed': rng.randint(-2147483648, 2147483647), 'Components': []}], 'Affixments': [], 'GridSize': [w, h], 'Version': 0}, 'rectMin': [spot[0], spot[1]], 'rectSize': [w, h], 'position': _position(pg['gridSize'], spot, (w, h), item.bounds_center), 'rotation': list(IDENTITY)})
        p.set_data(NAME, data)
        return n, spot
    if unreadable:
        details = '; '.join(f'page {n + 1}: {reason}' for n, reason in unreadable)
        raise UnreadableInventoryError(
            f'Cannot safely add {item.name} ({w}x{h}); unreadable inventory geometry: {details}. Nothing was added to those pages.'
        )
    if page is not None:
        raise NoRoomError(f'no room for {item.name} ({w}x{h})' + f' on page {page}')
    raise NoRoomError(f'no room for {item.name} ({w}x{h})')
