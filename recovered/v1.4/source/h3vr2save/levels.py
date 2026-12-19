from __future__ import annotations
import math
import struct
HAS_LEVELS = True
MAX_LEVEL = 250
XP_LIMIT = 536870912

def _f32(x: 'float') -> 'float':
    return struct.unpack('<f', struct.pack('<f', x))[0]

def _check_int(value: 'object', what: 'str') -> 'int':
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f'{what} must be an integer')
    return value

def level_for_xp(xp: 'int') -> 'int':
    _check_int(xp, 'XP')
    if xp < 0:
        raise ValueError("XP can't be negative")
    if xp >= XP_LIMIT:
        raise ValueError(f"XP must be below {XP_LIMIT}; the game's level formula overflows there")
    if xp < 1:
        return 1
    v = _f32(float(xp * 4))
    v = _f32(v / 125.0)
    v = _f32(v + 1.0)
    v = _f32(math.sqrt(v))
    v = _f32(v + 1.0)
    v = _f32(v * 0.5)
    return math.floor(v)

def xp_for_level(level: 'int') -> 'int':
    _check_int(level, 'level')
    if not 1 <= level <= MAX_LEVEL:
        raise ValueError(f'level must be between 1 and {MAX_LEVEL}')
    return 125 * level * (level - 1)

