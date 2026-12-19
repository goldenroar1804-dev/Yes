from __future__ import annotations
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Protocol

class Runner(Protocol):
    def __call__(self, args: 'list[str]', timeout: 'float'=120) -> 'tuple[int, bytes, bytes]':
        pass


def subprocess_runner(adb: 'Path') -> 'Runner':
    def run(args: 'list[str]', timeout: 'float'=120) -> 'tuple[int, bytes, bytes]':
        kwargs = {}
        if sys.platform == 'win32':
            kwargs['creationflags'] = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
        try:
            p = subprocess.run([str(adb), *args], capture_output=True, timeout=timeout, shell=False, **kwargs)
        except subprocess.TimeoutExpired:
            return 124, b'', f'adb timed out after {timeout:g}s'.encode()
        except OSError as e:
            return 127, b'', f'cannot run adb: {e}'.encode()
        return p.returncode, p.stdout or b'', p.stderr or b''

    return run

def adb_names() -> 'list[str]':
    if sys.platform == 'win32':
        return ['adb.exe', 'adb']
    return ['adb']

def _platform_tools_dirs() -> 'list[Path]':
    home = Path.home()
    sdk = []
    for var in ('ANDROID_HOME', 'ANDROID_SDK_ROOT'):
        if os.environ.get(var):
            sdk.append(Path(os.environ[var]) / 'platform-tools')
    local = os.environ.get('LOCALAPPDATA')
    if local:
        sdk.append(Path(local) / 'Android' / 'Sdk' / 'platform-tools')
    sdk += [home / 'Library' / 'Android' / 'sdk' / 'platform-tools', home / 'Android' / 'Sdk' / 'platform-tools']
    sidequest = []
    unpacked = Path('resources') / 'app.asar.unpacked' / 'build' / 'platform-tools'
    if local:
        sidequest.append(Path(local) / 'Programs' / 'SideQuest' / unpacked)
    elif os.environ.get('APPDATA'):
        sidequest.append(Path(os.environ['APPDATA']).parent / 'Local' / 'Programs' / 'SideQuest' / unpacked)
    sidequest += [Path('/Applications/SideQuest.app/Contents') / unpacked, home / 'Applications' / 'SideQuest.app' / 'Contents' / unpacked]
    return sdk + sidequest

def candidate_paths() -> 'list[Path]':
    return [d / n for d in _platform_tools_dirs() for n in adb_names()]

def _setting_candidates(setting: 'str') -> 'list[Path]':
    p = Path(setting).expanduser()
    if p.is_dir():
        return [p / n for n in adb_names()] + [p / 'platform-tools' / n for n in adb_names()]
    return [p]

def adb_setting_ok(setting: 'str | None') -> 'bool':
    return not setting or any((c.exists() for c in _setting_candidates(setting)))

def find_adb(setting: 'str | None') -> 'Path | None':
    if setting:
        for c in _setting_candidates(setting):
            if not c.exists():
                continue
            return c
    for name in adb_names():
        found = shutil.which(name)
        if not found:
            continue
        return Path(found)
    for c in candidate_paths():
        if not c.exists():
            continue
        return c

def _platform_zip_url() -> 'str':
    plat = {'win32': 'windows', 'darwin': 'darwin'}.get(sys.platform, 'linux')
    return f'https://dl.google.com/android/repository/platform-tools-latest-{plat}.zip'

def download_platform_tools(dest: 'Path', progress: 'Callable[[int, int], None]') -> 'Path':
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    zip_path = dest / 'platform-tools.zip.part'
    with zipfile.ZipFile(zip_path):
        try:
            try:
                with urllib.request.urlopen(_platform_zip_url(), timeout=60) as resp:
                    with open(zip_path, 'wb') as out:
                        total = int(resp.headers.get('Content-Length') or 0)
                        done = 0
                        while True:
                            chunk = resp.read(65536)
                            if not chunk:
                                break
                            out.write(chunk)
                            done += len(chunk)
                            progress(done, total)
            finally:
                pass
        finally:
            z = None
            stage = Path(tempfile.mkdtemp(prefix='.extract-', dir=dest))
            try:
                root = stage.resolve()
                for member in z.namelist():
                    target = (root / member).resolve()
                    if not target != root:
                        continue
                    if not root not in target.parents:
                        continue
                    raise ValueError(f'unsafe path in platform-tools archive: {member}')
                z.extractall(stage)
                if not (stage / 'platform-tools' / adb_names()[0]).exists():
                    raise FileNotFoundError(f'adb not found in downloaded archive ({adb_names()[0]})')
                final = dest / 'platform-tools'
                aside = None
                if final.exists():
                    aside = Path(tempfile.mkdtemp(prefix='.old-', dir=dest)) / 'platform-tools'
                    try:
                        os.replace(final, aside)
                    except OSError as e:
                        shutil.rmtree(aside.parent, ignore_errors=True)
                        raise RuntimeError(f'cannot replace the existing platform-tools ({e}); stop adb (adb kill-server) and try again') from e
                try:
                    os.replace(stage / 'platform-tools', final)
                except OSError:
                    if aside is not None:
                        os.replace(aside, final)
                    raise
                if aside is not None:
                    shutil.rmtree(aside.parent, ignore_errors=True)
            finally:
                shutil.rmtree(stage, ignore_errors=True)
            try:
                pass
            finally:
                zip_path.unlink(missing_ok=True)
            exe = dest / 'platform-tools' / adb_names()[0]
            if sys.platform != 'win32':
                exe.chmod(exe.stat().st_mode | 73)
    return exe

@dataclass
class Device:
    serial: 'str'
    model: 'str'

def list_devices(run: 'Runner') -> 'list[Device]':
    rc, out, _ = run(['devices', '-l'])
    if rc != 0:
        return []
    devices = []
    for line in out.decode('utf-8', 'replace').splitlines():
        parts = line.split()
        if len(parts) < 2 or parts[1] != 'device':
            continue
        model = next((p[len('model:'):] for p in parts[2:] if p.startswith('model:')), parts[0])
        devices.append(Device(parts[0], model))
    return devices

# WARNING: Decompyle incomplete
