from __future__ import annotations
import copy
import re
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path
from .backups import copier
from .backups.store import Backup, BackupStore
from .devices.headset import Headset
from .model.errors import ProfileNotFoundError
from .model.guards import run_state
from .model.profile import (SUBDIR, SUFFIX, Profile)
_PROFILE = re.compile('^Profile(\\d+)$')

class GuardError(Exception):
    pass

class RunStateUnreadableError(GuardError):
    pass

@dataclass
class PushResult:
    ok: 'bool'
    backup: 'Backup | None'
    mismatched: 'list[str]'

def _refuse_if_running(h: 'Headset') -> 'None':
    if h.is_game_running():
        raise GuardError('H3VR2 is running on the headset. Quit the game completely, then try again.')

def _refuse_if_run_in_progress(folder: 'Path', n: 'int') -> 'None':
    try:
        p = Profile.load(folder)
    except ProfileNotFoundError:
        raise GuardError(f'Profile{n} has no save data, so there is nothing to apply edits to. Use restore to put a whole backup in place instead.') from None
    state = run_state(p)
    if state == 'never_run':
        raise GuardError(f'Profile{n} has not done a facility run yet. For safety the editor only edits saves that have done at least one run. Play one run in this save in the game, quit the game, then try again.')
    if state != 'none':
        raise GuardError(f'Profile{n} has a run in progress (or its run state cannot be read). Finish or abandon the run in the game, quit, then try again.')

def _refuse_if_pull_incomplete(h: 'Headset', n: 'int', pulled: 'Path') -> 'None':
    got, there = set(copier.md5s(pulled)), set(h.remote_md5s(n))
    if got != there:
        gone = sorted(there - got) + [f'{x} (extra)' for x in sorted(got - there)]
        raise GuardError(f'The copy of Profile{n} pulled from the headset is incomplete or differs from what is on the headset ({', '.join(gone)}), so it cannot be checked safely. Nothing was written. Check the USB connection and try again.')

def _refuse_if_run_not_known_clear(folder: 'Path', n: 'int', replace_unreadable: 'bool') -> 'None':
    if not _has_files(folder):
        return
    try:
        state = run_state(Profile.load(folder))
    except ProfileNotFoundError:
        state = 'unknown'
    if state == 'run':
        raise GuardError(f'Profile{n} has a run in progress. Finish or abandon the run in the game, quit, then try again.')
    if state == 'unknown' and not replace_unreadable:
        raise RunStateUnreadableError(f'The run state of Profile{n} could not be read (the slot may be damaged, or saved by a newer version of the game), so it cannot be checked for a run in progress. Replace it with this backup anyway? Profile{n} is backed up first.')

def _refuse_if_in_store(folder: 'Path', store: 'BackupStore') -> 'None':
    if copier.is_inside(folder, store.root):
        raise GuardError(f'{folder} is inside the backup folder {store.root}. Backups are kept exactly as they were made; restore it, or copy it somewhere else first, then save the edits there.')
    if copier.is_inside(store.root, folder):
        raise GuardError(f'The backup folder {store.root} is inside {folder}. Writing there could damage the backups; choose a backup folder somewhere else.')

def _would_write(edited: 'Profile') -> 'dict[str, bytes]':
    with tempfile.TemporaryDirectory(prefix='h3vr2save-') as t:
        stage = Path(t) / 'Profile'
        copy.deepcopy(edited).write(stage)
        return {name: (stage / SUBDIR / (name + SUFFIX)).read_bytes() for name in edited.dirty()}
    None

def _refuse_if_changed(folder: 'Path', edited: 'Profile', where: 'str') -> 'None':
    result = _would_write(edited)
    missing, changed = [], []
    for name in sorted(edited.dirty()):
        f = folder / SUBDIR / (name + SUFFIX)
        try:
            now = f.read_bytes()
        except FileNotFoundError:
            missing.append(name)
            continue
        if now != edited.base_bytes(name) and now != result[name]:
            changed.append(name)
    if missing:
        raise GuardError(f'{where} is missing {', '.join(missing)}, which the edits change. Reload the profile from there, make the edits again, then save.')
    if changed:
        raise GuardError(f'{where} is not what this profile was loaded from ({', '.join(changed)} differ): it changed after loading (the game was played, or another save or restore wrote it), or it is a different profile. Saving now would overwrite that. Reload the profile from there, make the edits again, then save.')

def _has_files(folder: 'Path') -> 'bool':
    return any((p.is_file() and not copier.is_os_metadata(p.name) for p in Path(folder).rglob('*')))

def backup_made(e: 'BaseException') -> 'Backup | None':
    return getattr(e, 'h3vr2save_backup', None)

def _note_backup(e: 'BaseException', backup: 'Backup | None') -> 'None':
    if backup is not None:
        try:
            e.h3vr2save_backup = backup
        except AttributeError:
            pass

def _verify(backup: 'Backup | None', expected: 'dict[str, str]', actual: 'dict[str, str]') -> 'PushResult':
    mismatched = sorted((k for k in expected.keys() | actual.keys() if expected.get(k) != actual.get(k)))
    return PushResult(ok=not mismatched, backup=backup, mismatched=mismatched)

def save_to_headset(h: 'Headset', n: 'int', edited: 'Profile', store: 'BackupStore', workdir: 'Path') -> 'PushResult':
    if not edited.dirty():
        return PushResult(ok=True, backup=None, mismatched=[])
    _refuse_if_running(h)
    workdir = Path(workdir)
    workdir.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix='pull-', dir=workdir))
    try:
        pulled = h.pull_profile(n, tmp)
        _refuse_if_pull_incomplete(h, n, pulled)
        _refuse_if_run_in_progress(pulled, n)
        _refuse_if_changed(pulled, edited, f'Profile{n} on the headset')
        backup = store.create(pulled, source='headset', serial=h.serial, game_version=h.game_version(), profile=n)
        copy.deepcopy(edited).write(pulled)
        expected = copier.md5s(pulled)
        _refuse_if_running(h)
        h.push_profile(pulled, n)
        shutil.rmtree(tmp, ignore_errors=True)
        return _verify(backup, expected, h.remote_md5s(n))
    except BaseException as e:
        _note_backup(e, backup)
        raise
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

def save_to_folder(folder: 'Path', edited: 'Profile', store: 'BackupStore') -> 'PushResult':
    folder = Path(folder)
    m = _PROFILE.match(folder.name)
    if not m or not folder.is_dir():
        raise GuardError(f'{folder} is not a Profile<N> folder.')
    _refuse_if_in_store(folder, store)
    if not edited.dirty():
        return PushResult(ok=True, backup=None, mismatched=[])
    try:
        Profile.load(folder)
    except ProfileNotFoundError:
        raise GuardError(f'{folder} has no save data, so there is nothing to apply edits to.') from None
    _refuse_if_run_in_progress(folder, int(m.group(1)))
    _refuse_if_changed(folder, edited, str(folder))
    backup = store.create(folder, source='folder', serial=None, game_version=None, profile=int(m.group(1)))
    try:
        with tempfile.TemporaryDirectory(prefix='h3vr2save-') as t:
            stage = Path(t) / folder.name
            copier.copy_tree(folder, stage)
            copy.deepcopy(edited).write(stage)
            expected = copier.md5s(stage)
        copy.deepcopy(edited).write(folder)
    except BaseException as e:
        _note_backup(e, backup)
        raise
    return _verify(backup, expected, copier.md5s(folder))

def restore(backup: 'Backup', target: 'Headset | Path', n: 'int', store: 'BackupStore', *, replace_unreadable_run_state: 'bool'=False) -> 'PushResult':
    src = backup.profile_dir
    if not src.is_dir():
        raise GuardError(f'The backup folder {src} is missing.')
    sums = copier.md5s(src)
    if sums != backup.md5s:
        raise GuardError(f'The backup in {backup.path} has changed or is damaged since it was made (its files do not match its checksums: {copier.describe_differences(backup.md5s, sums)}). Not restoring it.')
    if not sums:
        raise GuardError(f'The backup in {backup.path} holds no files. Not restoring it.')
    if isinstance(target, Headset):
        h = target
        _refuse_if_running(h)
        prior = None
        with tempfile.TemporaryDirectory(prefix='h3vr2save-') as t:
            if n in h.profiles():
                pulled = h.pull_profile(n, Path(t))
                if not _has_files(pulled):
                    there = h.remote_md5s(n)
                    if there:
                        raise GuardError(f'Profile{n} on the headset holds files ({', '.join(sorted(there))}), but none came over when it was pulled, so it cannot be backed up first. Not restoring. Check the USB connection and try again.')
                if _has_files(pulled):
                    _refuse_if_pull_incomplete(h, n, pulled)
                _refuse_if_run_not_known_clear(pulled, n, replace_unreadable_run_state)
                if _has_files(pulled):
                    prior = store.create(pulled, source='headset', serial=h.serial, game_version=h.game_version(), profile=n)
        try:
            _refuse_if_running(h)
            h.push_profile(src, n)
        except BaseException as e:
            _note_backup(e, prior)
            raise
        return _verify(prior, sums, h.remote_md5s(n))
    dst = Path(target) / f'Profile{n}'
    _refuse_if_in_store(dst, store)
    if dst.exists() and not dst.is_dir():
        raise GuardError(f'{dst} is a file, not a profile folder. Move or rename it, then try again; restore only replaces Profile<N> folders.')
    prior = None
    if dst.exists() and _has_files(dst):
        prior = store.create(dst, source='folder', serial=None, game_version=None, profile=n)
    try:
        copier.replace_tree(src, dst)
    except BaseException as e:
        _note_backup(e, prior)
        raise
    return _verify(prior, sums, copier.md5s(dst))

