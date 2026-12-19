from pathlib import Path
import re
import shlex
from kivy.utils import platform
QUEST_SAVE_DIR = '/sdcard/Android/data/com.rustltd.h3vr2/files/SaveData'
SHIZUKU_CACHE = Path('/sdcard/Download/.h3vr2_shizuku_cache')

def shizuku_status() -> tuple[bool, bool, str]:
    if platform != 'android':
        return (False, False, 'Not Android')
    try:
        from jnius import autoclass
        Shizuku = autoclass('rikka.shizuku.Shizuku')
        if not Shizuku.pingBinder():
            return (False, False, 'Shizuku/Bytezuku service not running (start Shizuku app first)')
        granted = Shizuku.checkSelfPermission() == 0
        return True, granted, 'Shizuku/Bytezuku READY' if granted else 'Shizuku/Bytezuku running (permission needed)'
    except Exception as err:
        return False, False, f'Shizuku/Bytezuku check error: {err}'

def request_shizuku_permission() -> str:
    running, granted, msg = shizuku_status()
    if not running:
        return msg
    if granted:
        return 'Shizuku/Bytezuku already granted!'
    try:
        from jnius import autoclass
        Shizuku = autoclass('rikka.shizuku.Shizuku')
        Shizuku.requestPermission(1001)
        return 'Requested Shizuku/Bytezuku permission -> Tap Allow, then tap RESCAN SAVES!'
    except Exception as err:
        return f'Shizuku/Bytezuku request error: {err}'

def _run_shizuku_cmd(cmd: str) -> tuple[int, str]:
    from jnius import autoclass
    Shizuku = autoclass('rikka.shizuku.Shizuku')
    proc = Shizuku.newProcess(['sh', '-c', cmd], None, None)
    code = proc.waitFor()
    return code, f'exit={code}'

def pull_via_shizuku() -> tuple[Path | None, str]:
    running, granted, msg = shizuku_status()
    if not running or not granted:
        return None, msg
    try:
        SHIZUKU_CACHE.mkdir(parents=True, exist_ok=True)
        cmd = f'rm -rf {SHIZUKU_CACHE}/* && cp -r {QUEST_SAVE_DIR}/* {SHIZUKU_CACHE}/'
        code, info = _run_shizuku_cmd(cmd)
        if code != 0:
            return None, f'Shizuku/Bytezuku pull failed ({info}) - is H3VR2 installed?'
    except Exception as err:
        return None, f'Shizuku/Bytezuku pull error: {err}'
    try:
        profiles = [p.name for p in SHIZUKU_CACHE.iterdir() if p.is_dir() if (p / 'footlong.base').is_dir()]
        if not profiles:
            return (None, 'Shizuku/Bytezuku connected, but no Profile folders found in SaveData')
        return SHIZUKU_CACHE, f'Shizuku/Bytezuku pulled {', '.join(sorted(profiles))} directly from Quest SaveData!'
    except Exception as err:
        return None, f'Shizuku/Bytezuku pull error: {err}'

def _push_script(slot: str, local_slot: Path) -> str:
    """Build a guarded, staged whole-profile replacement script for Shizuku."""
    if not isinstance(slot, str) or not re.fullmatch(r"Profile[0-9]+", slot):
        raise ValueError(f"Invalid profile slot: {slot!r}")
    save_root = QUEST_SAVE_DIR
    target = f"{save_root}/{slot}"
    stage = f"{save_root}/.{slot}.h3vr2save_new"
    old = f"{save_root}/.{slot}.h3vr2save_old"
    q = shlex.quote
    local = q(str(Path(local_slot)))
    return (
        "set -eu; "
        "if pidof com.rustltd.h3vr2 >/dev/null 2>&1 "
        "|| ps -A 2>/dev/null | grep -q '[c]om.rustltd.h3vr2'; "
        "then echo H3VR2_RUNNING; exit 20; fi; "
        f"if [ -e {q(old)} ]; then echo ORPHANED_OLD; exit 22; fi; "
        f"mkdir -p {q(save_root)}; "
        f"rm -rf {q(stage)}; mkdir -p {q(stage)}/footlong.base; "
        f"cp -R {local}/. {q(stage)}/footlong.base/; "
        f"if [ -e {q(target)} ]; then mv {q(target)} {q(old)}; fi; "
        f"if mv {q(stage)} {q(target)}; then rm -rf {q(old)}; "
        f"else if [ -e {q(old)} ]; then mv {q(old)} {q(target)}; fi; "
        "exit 21; fi"
    )


def push_via_shizuku(slot: str) -> tuple[bool, str]:
    running, granted, msg = shizuku_status()
    if not running or not granted:
        return False, msg
    try:
        if not re.fullmatch(r'Profile[0-9]+', slot):
            return False, f'Invalid profile slot: {slot!r}'
        local_slot = SHIZUKU_CACHE / slot / 'footlong.base'
        if not local_slot.is_dir() or not any(local_slot.glob('*.json.gz')):
            return (False, 'No complete Shizuku/Bytezuku cached profile')
        code, info = _run_shizuku_cmd(_push_script(slot, local_slot))
        if code == 20 or 'H3VR2_RUNNING' in info:
            return False, 'H3VR2 is still running. Quit the game completely before syncing the edited save.'
        if code == 22 or 'ORPHANED_OLD' in info:
            return False, 'A previous Shizuku replacement left a recovery folder. Do not sync again yet; restore the .h3vr2save_old folder to its Profile folder first.'
        if code != 0:
            return False, f'Shizuku/Bytezuku staged profile replacement failed ({info}); the previous profile is retained when rollback succeeds.'
        return True, 'Shizuku/Bytezuku replaced the complete Quest profile successfully.'
    except Exception as err:
        return False, f'Shizuku/Bytezuku push error: {err}'
