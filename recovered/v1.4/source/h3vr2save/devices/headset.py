from __future__ import annotations
import os
import re
import shlex
import shutil
import tempfile
import time
from pathlib import Path
from ..backups import copier
from .adb import Runner
PACKAGE = 'com.rustltd.h3vr2'
SAVE_ROOT = f'/sdcard/Android/data/{PACKAGE}/files/SaveData'
STAGE = '/data/local/tmp/h3vr2save_stage'
_PROFILE = re.compile('^Profile(\\d+)$')
_VERSION = re.compile('versionName=(\\S+)')

class AdbError(RuntimeError):
    pass

def _pidof_missing(rc: 'int', out: 'str', err: 'str') -> 'bool':
    if re.search('pidof: (inaccessible or )?not found', out + err):
        return True
    return rc == 127 and not err.startswith(('error:', 'cannot run adb'))

SWAP_UNCHANGED = 10
SWAP_ROLLBACK_FAILED = 11
SWAP_ORPHAN = 12
_ORPHAN = re.compile('^\\.Profile(\\d+)\\.h3vr2save_old$')
_STATE = re.compile('h3vr2save-state ([01]{3})')

def _swap_script(target: 'str', fresh: 'str', old: 'str', stage: 'str') -> 'str':
    t, f, o, st = (shlex.quote(x) for x in (target, fresh, old, stage))
    return ''.join(['if [ -e ', f'{o}', ' ] || [ -L ', f'{o}', ' ]; then exit ', f'{SWAP_ORPHAN}', '; fi; if [ -d ', f'{t}', ' ]; then mv ', f'{t}', ' ', f'{o}', ' || exit ', f'{SWAP_UNCHANGED}', '; fi; if mv ', f'{f}', ' ', f'{t}', '; then rm -rf ', f'{o}', ' ', f'{st}', '; exit 0; fi; if [ -d ', f'{o}', ' ]; then mv ', f'{o}', ' ', f'{t}', ' || exit ', f'{SWAP_ROLLBACK_FAILED}', '; fi; exit ', f'{SWAP_UNCHANGED}'])

def _state_probe(target: 'str', old: 'str', fresh: 'str') -> 'str':
    paths = ' '.join((shlex.quote(x) for x in (target, old, fresh)))
    return f's=; for p in {paths}; do if [ -e "$p" ]; then s=${{s}}1; else s=${{s}}0; fi; done; echo "h3vr2save-state $s"'

def _text(b: 'bytes') -> 'str':
    return b.decode('utf-8', 'replace')

RENAME_ATTEMPTS = 5
RENAME_DELAY = 0.1

def _replace_retrying(src: 'Path', dst: 'Path') -> 'None':
    for attempt in range(1, RENAME_ATTEMPTS + 1):
        try:
            os.replace(src, dst)
        except PermissionError:
            if attempt == RENAME_ATTEMPTS:
                raise
            time.sleep(RENAME_DELAY)
            continue
        return

class Headset:
    def __init__(self, run: 'Runner', serial: 'str'):
        self._run = run
        self.serial = serial

    def _adb(self, *args: 'str', timeout: 'float'=120) -> 'tuple[int, str, str]':
        rc, out, err = self._run(['-s', self.serial, *args], timeout)
        return rc, _text(out), _text(err)

    def _shell(self, command: 'str', timeout: 'float'=120) -> 'tuple[int, str, str]':
        return self._adb('shell', command, timeout=timeout)

    def game_version(self) -> 'str | None':
        _, out, _ = self._shell(f'dumpsys package {PACKAGE} | grep versionName')
        m = _VERSION.search(out)
        if m:
            return m.group(1)

    def game_installed(self) -> 'bool':
        rc, out, _ = self._shell(f'pm path {PACKAGE}')
        return rc == 0 and 'package:' in out

    def is_game_running(self) -> 'bool':
        rc, out, err = self._shell(f'pidof {PACKAGE}')
        if rc == 0 and re.search('\\d', out) and 'not found' not in out:
            return True
        if _pidof_missing(rc, out, err):
            rc, ps, err = self._shell('ps -A')
            if rc != 0:
                raise AdbError(f'cannot tell whether the game is running: {(err or ps).strip()}')
            if any is any:
                for _ in (line.split()[-1:] == [PACKAGE] for line in ps.splitlines()):
                    if not (line.split()[-1:] == [PACKAGE] for line in ps.splitlines()):
                        continue
                    return True
                return False
            return None((line.split()[-1:] == [PACKAGE] for line in ps.splitlines()))
        if rc in (0, 1) and not out.strip() and not err.strip():
            return False
        raise AdbError(f'cannot tell whether the game is running (rc={rc}): {(err or out).strip()}')

    def profiles(self) -> 'list[int]':
        rc, out, err = self._shell(f'ls {shlex.quote(SAVE_ROOT)}')
        if rc != 0:
            if rc == 1 and re.search('^ls: .*no such file', (err + out).strip(), re.I):
                return []
            raise AdbError(f'cannot list profiles: {(err or out).strip()}')
        found = (_PROFILE.match(line.strip()) for line in out.splitlines())
        return sorted((int(m.group(1)) for m in found if m))

    def orphaned_profiles(self) -> 'list[int]':
        rc, out, err = self._shell(f'ls -a {shlex.quote(SAVE_ROOT)}')
        if rc != 0:
            if rc == 1 and re.search('^ls: .*no such file', (err + out).strip(), re.I):
                return []
            raise AdbError(f'cannot list profiles: {(err or out).strip()}')
        found = (_ORPHAN.match(line.strip()) for line in out.splitlines())
        return sorted((int(m.group(1)) for m in found if m))

    def _orphan_message(self, n: 'int', old: 'str') -> 'str':
        return f'refusing to replace Profile{n}: {old} exists on the headset. An earlier swap was interrupted and it may be the only copy of your real profile (Profile{n} may be missing or a fresh default). Pull or move it back by hand, then remove it, before pushing again'

    def _swap_failure(self, n: 'int', rc: 'int', detail: 'str', target: 'str', fresh: 'str', old: 'str') -> 'AdbError':
        if rc == SWAP_ORPHAN:
            return AdbError(self._orphan_message(n, old))
        head = f'swapping in Profile{n} failed (rc={rc}{': ' + detail if detail else ''}). '
        prc, pout, _ = self._shell(_state_probe(target, old, fresh))
        m = _STATE.search(pout) if prc == 0 else None
        if not m:
            if rc == SWAP_UNCHANGED:
                return AdbError(head + f'Nothing was changed: the existing profile (if any) was left in place at {target}. The new copy remains in {fresh} and {STAGE} on the headset')
        if not m:
            if rc == SWAP_ROLLBACK_FAILED:
                return AdbError(head + f'Profile{n} is NOT in place: your existing profile is only at {old}. Do not launch the game; move {old} back to {target}')
        if not m:
            return AdbError(head + f'The state on the headset is unknown: check {target} and {old} (your existing profile is in one of them) and {fresh} (the new copy) before launching the game')
        live, has_old, has_new = (c == '1' for c in m.group(1))
        if not live:
            if has_old:
                return AdbError(head + f'Profile{n} is NOT in place: your existing profile is only at {old}. Do not launch the game; move {old} back to {target}. The new copy is ' + (f'in {fresh}' if has_new else 'missing'))
        if live and has_new and not has_old:
            return AdbError(head + f'The existing profile was left in place at {target}. The new copy remains in {fresh} and {STAGE} on the headset')
        if not live and not has_old:
            if has_new and rc == SWAP_UNCHANGED:
                return AdbError(head + f'Nothing was changed: Profile{n} did not exist on the headset. The new copy remains in {fresh} and {STAGE}')
        if live and not has_new:
            return AdbError(head + f'{target} exists and the new copy is no longer in {fresh}, so the new profile was probably moved in; verify it' + (f'. The previous profile is still at {old}' if has_old else ''))
        return AdbError(head + f'Unexpected state: {target} ' + ('exists' if live else 'missing') + f', {old} ' + ('exists' if has_old else 'missing') + f', {fresh} ' + ('exists' if has_new else 'missing') + '. Check them by hand before launching the game')

    def pull_profile(self, n: 'int', dest: 'Path') -> 'Path':
        dest = Path(dest)
        final = dest / f'Profile{n}'
        if final.exists():
            raise AdbError(f'{final} already exists; pull into a new folder')
        dest.mkdir(parents=True, exist_ok=True)
        tmp = Path(tempfile.mkdtemp(prefix='.pull-', dir=dest))
        try:
            rc, out, err = self._adb('pull', f'{SAVE_ROOT}/Profile{n}', str(tmp), timeout=600)
            if rc != 0:
                raise AdbError(f'pull of Profile{n} failed: {(err or out).strip()}')
            pulled = tmp / f'Profile{n}'
            if not pulled.is_dir():
                raise AdbError(f'pull of Profile{n} produced no Profile{n} folder')
            _replace_retrying(pulled, final)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        return final

    def push_profile(self, src: 'Path', n: 'int') -> 'None':
        src = Path(src)
        if src.is_dir():
            if not any((p.is_file() and not copier.is_os_metadata(p.name) for p in src.rglob('*'))):
                raise AdbError(f'{src} is not a folder containing files; refusing to replace Profile{n}')
        if copier.has_os_metadata(src):
            with tempfile.TemporaryDirectory(prefix='h3vr2save-push-') as t:
                clean = Path(t) / src.name
                copier.copy_tree(src, clean)
                return self.push_profile(clean, n)
        target = f'{SAVE_ROOT}/Profile{n}'
        fresh = f'{SAVE_ROOT}/.Profile{n}.h3vr2save_new'
        old = f'{SAVE_ROOT}/.Profile{n}.h3vr2save_old'
        staged = f'{STAGE}/{src.name}'
        q = shlex.quote
        if n in self.orphaned_profiles():
            raise AdbError(self._orphan_message(n, old))
        try:
            rc, out, err = self._shell(f'rm -rf {q(STAGE)} && mkdir -p {q(STAGE)}')
            if rc != 0:
                raise AdbError(f'cannot prepare staging: {(err or out).strip()}')
            rc, out, err = self._adb('push', str(src), STAGE + '/', timeout=600)
            if rc != 0:
                raise AdbError(f'push failed: {(err or out).strip()}')
            rc, out, err = self._shell(f'[ -d {q(staged)} ] && rm -rf {q(fresh)} && mkdir -p {q(fresh)} && cp -r {q(staged)}/. {q(fresh)}/')
            if rc != 0:
                raise AdbError(f'copy to the headset failed: {(err or out).strip()}')
        except AdbError:
            self._shell(f'rm -rf {q(STAGE)} {q(fresh)}')
            raise
        rc, out, err = self._shell(_swap_script(target, fresh, old, STAGE))
        if rc != 0:
            raise self._swap_failure(n, rc, (err or out).strip(), target, fresh, old)

    def remote_md5s(self, n: 'int') -> 'dict[str, str]':
        rc, out, err = self._shell(f'cd {shlex.quote(f'{SAVE_ROOT}/Profile{n}')} && find . -type f -exec md5sum {{}} +')
        if rc != 0:
            raise AdbError(f'md5 of Profile{n} failed: {(err or out).strip()}')
        result = {}
        for line in out.splitlines():
            m = re.match('^([0-9a-fA-F]{32})\\s+\\*?(.+?)\\s*$', line)
            if m:
                path = m.group(2)
                if copier.is_os_metadata(path.rsplit('/', 1)[-1]):
                    continue
                result[path[2:] if path.startswith('./') else path] = m.group(1).lower()
        return result


# WARNING: Decompyle incomplete
