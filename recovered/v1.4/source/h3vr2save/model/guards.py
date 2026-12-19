from __future__ import annotations
from .profile import Profile
_FILE = 'FacilityRunInProgress'
_HISTORY = 'FacilityRunHistory'

def run_state(p: 'Profile') -> 'str':
    names = p.names()
    if _FILE not in names:
        if _HISTORY in names:
            return 'none'
        return 'never_run'
    try:
        d = p.data(_FILE)
    except Exception:
        return 'unknown'
    if not isinstance(d, dict) or 'run' not in d:
        return 'unknown'
    if d['run'] is None:
        return 'none'
    return 'run'

def run_in_progress(p: 'Profile') -> 'bool':
    return run_state(p) != 'none'

