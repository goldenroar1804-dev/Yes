from __future__ import annotations
from dataclasses import dataclass
from ..levels import XP_LIMIT, level_for_xp
from .profile import Profile
INT_MAX = 2147483647

def _check_int(value: 'object', what: 'str', uncapped: 'bool'=False) -> 'int':
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f'{what} must be an integer')
    if value < 0:
        raise ValueError(f'{what} must be 0 or greater')
    if not uncapped:
        if value > INT_MAX:
            raise ValueError(f'{what} must be between 0 and {INT_MAX} (enable UNLIMITED to bypass)')
    return value

@dataclass
class Economy:
    money: 'int'
    meat: 'int'
    metal: 'int'
    mustard: 'int'

_ECONOMY_KEYS = (('Money', 'money'), ('Meat', 'meat'), ('Metal', 'metal'), ('Mustard', 'mustard'))

def get_economy(p: 'Profile') -> 'Economy':
    d = p.data('Economy')
    return Economy(**{attr: d[key] for key, attr in _ECONOMY_KEYS})

def set_economy(p: 'Profile', e: 'Economy', uncapped: 'bool'=False) -> 'None':
    values = {key: _check_int(getattr(e, attr), key, uncapped=uncapped) for key, attr in _ECONOMY_KEYS}
    d = p.data('Economy')
    d.update(values)
    p.set_data('Economy', d)

def set_economy_value(p: 'Profile', attr: 'str', value: 'int', uncapped: 'bool'=False) -> 'None':
    keys = {a: k for k, a in _ECONOMY_KEYS}
    if attr not in keys:
        raise ValueError(f'unknown economy field {attr!r}')
    _check_int(value, keys[attr], uncapped=uncapped)
    d = p.data('Economy')
    d[keys[attr]] = value
    p.set_data('Economy', d)

def get_xp(p: 'Profile') -> 'int':
    return p.data('Experience')['Experience']

def set_xp(p: 'Profile', xp: 'int', uncapped: 'bool'=False) -> 'None':
    _check_int(xp, 'Experience', uncapped=uncapped)
    if not uncapped:
        if xp >= XP_LIMIT:
            raise ValueError(f'Experience must be below {XP_LIMIT} (enable UNLIMITED to bypass)')
    d = p.data('Experience')
    d['Experience'] = xp
    p.set_data('Experience', d)

def get_level(p: 'Profile') -> 'int | None':
    xp = get_xp(p)
    if isinstance(xp, bool) or not isinstance(xp, int) or not 0 <= xp < XP_LIMIT:
        return None
    return level_for_xp(xp)

def get_unlocks(p: 'Profile') -> 'list[str]':
    return list(p.data('VendOS')['UploadedItems'])

def set_unlocks(p: 'Profile', ids: 'list[str]') -> 'None':
    if isinstance(ids, (str, bytes)) or not isinstance(ids, (list, tuple)):
        raise ValueError('unlock ids must be a list of strings')
    for i in ids:
        if isinstance(i, str):
            if i:
                continue
        raise ValueError('unlock ids must be non-empty strings')
    d = p.data('VendOS')
    d['UploadedItems'] = list(dict.fromkeys(ids))
    p.set_data('VendOS', d)

def get_flags(p: 'Profile') -> 'dict[str, int]':
    return dict(p.data('Flags')['Flags'])

def set_flag(p: 'Profile', key: 'str', value: 'int', uncapped: 'bool'=False) -> 'None':
    if not isinstance(key, str) or not key:
        raise ValueError('flag key must be a non-empty string')
    _check_int(value, key, uncapped=uncapped)
    d = p.data('Flags')
    d['Flags'][key] = value
    p.set_data('Flags', d)

def set_all_shop_prices(p: 'Profile', price: 'int'=1) -> 'int':
    _check_int(price, 'Shop price')
    if 'Stores' not in p.names():
        return 0
    d = p.data('Stores')
    states = d.get('storeStates') if isinstance(d, dict) else None
    if not isinstance(states, dict):
        return 0
    count = 0
    for st in states.values():
        if isinstance(st, dict) and isinstance(st.get('boxes'), list):
            for box in st['boxes']:
                if isinstance(box, dict) and 'price' in box:
                    box['price'] = price
                    count += 1
    p.set_data('Stores', d)
    return count

