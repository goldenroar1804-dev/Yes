from pathlib import Path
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

def push_via_shizuku(slot: str) -> tuple[bool, str]:
    running, granted, msg = shizuku_status()
    if not running or not granted:
        return False, msg
    local_slot = SHIZUKU_CACHE / slot / 'footlong.base'
    if not local_slot.is_dir():
        return (False, 'No Shizuku/Bytezuku cached slot')
    try:
        dest = f'{QUEST_SAVE_DIR}/{slot}/footlong.base'
        cmd = f'mkdir -p {dest} && cp -f {local_slot}/*.json.gz {dest}/'
        code, info = _run_shizuku_cmd(cmd)
        return code == 0, 'Shizuku/Bytezuku wrote changes straight into Quest Android/data!' if code == 0 else f'Shizuku/Bytezuku push failed ({info})'
    except Exception as err:
        return False, f'Shizuku/Bytezuku push error: {err}'

