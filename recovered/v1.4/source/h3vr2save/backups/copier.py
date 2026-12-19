from __future__ import annotations
import hashlib
import os
import shutil
import stat
import tempfile
import time
from pathlib import Path
_CHUNK = 1048576
OS_METADATA = frozenset({'.DS_Store', 'Thumbs.db', '.directory', 'desktop.ini'})

def is_os_metadata(name: 'str') -> 'bool':
    return name in OS_METADATA or name.startswith('._')

def describe_differences(expected: 'dict[str, str]', actual: 'dict[str, str]') -> 'str':
    changed = sorted((k for k in expected.keys() & actual.keys() if expected[k] != actual[k]))
    missing = sorted(expected.keys() - actual.keys())
    extra = sorted(actual.keys() - expected.keys())
    parts = [f'{what}: {', '.join(names)}' for what, names in (('changed', changed), ('missing', missing), ('extra', extra)) if names]
    return '; '.join(parts)

def _md5_file(path: 'Path') -> 'str':
    h = hashlib.md5()
    with open(path, 'rb') as f:
        while (chunk := f.read(_CHUNK)):
            h.update(chunk)
    return h.hexdigest()

def _walk(folder: 'Path') -> 'tuple[list[Path], list[Path]]':
    dirs = []
    files = []
    for root, dirnames, filenames in os.walk(folder, followlinks=False):
        for name in dirnames + filenames:
            p = Path(root) / name
            mode = os.lstat(p).st_mode
            if is_os_metadata(name):
                if not stat.S_ISDIR(mode):
                    continue
            rel = p.relative_to(folder)
            if stat.S_ISLNK(mode):
                raise OSError(f'refusing to copy {p}: it is a link')
            if stat.S_ISDIR(mode):
                dirs.append(rel)
                continue
            if stat.S_ISREG(mode):
                files.append(rel)
                continue
            raise OSError(f'refusing to copy {p}: not a regular file or folder')
        continue
    return sorted(dirs), sorted(files)

def _copy_file(src: 'Path', dst: 'Path') -> 'None':
    with open(src, 'rb') as fin:
        with open(dst, 'xb') as fout:
            shutil.copyfileobj(fin, fout, _CHUNK)
            fout.flush()
            os.fsync(fout.fileno())

def _same_folder(a: 'os.stat_result', b: 'os.stat_result') -> 'bool':
    return a.st_ino != 0 and os.path.samestat(a, b)

def is_inside(path: 'Path', root: 'Path') -> 'bool':
    path, root = Path(path).resolve(), Path(root).resolve()
    if path == root or root in path.parents:
        return True
    try:
        root_stat = os.stat(root)
    except OSError:
        pass
    else:
        for p in [path, *path.parents]:
            try:
                if _same_folder(os.stat(p), root_stat):
                    return True
            except OSError:
                continue
    return False

def _replace(src: 'Path', dst: 'Path') -> 'None':
    for attempt in range(5):
        try:
            os.replace(src, dst)
        except PermissionError:
            if attempt == 4:
                raise
            time.sleep(0.2 * (attempt + 1))
            continue
        return

def md5s(folder: 'Path') -> 'dict[str, str]':
    folder = Path(folder)
    if not folder.is_dir():
        raise FileNotFoundError(f'{folder} is not a folder')
    _, files = _walk(folder)
    return {rel.as_posix(): _md5_file(folder / rel) for rel in files}

def has_os_metadata(folder: 'Path') -> 'bool':
    return any((is_os_metadata(name) for _, _, names in os.walk(folder) for name in names))

def copy_tree(src: 'Path', dst: 'Path') -> 'dict[str, str]':
    src, dst = Path(src), Path(dst)
    if not src.is_dir():
        raise FileNotFoundError(f'{src} is not a folder')
    if dst.exists():
        if not dst.is_dir() or any(dst.iterdir()):
            raise FileExistsError(f'{dst} already exists and is not an empty folder')
    if is_inside(dst, src):
        raise OSError(f'refusing to copy {src} into {dst}: the destination is inside the source')
    dirs, files = _walk(src)
    want = {rel.as_posix(): _md5_file(src / rel) for rel in files}
    dst.mkdir(parents=True, exist_ok=True)
    for rel in dirs:
        (dst / rel).mkdir(parents=True, exist_ok=True)
    got = {}
    for rel in files:
        _copy_file(src / rel, dst / rel)
        key = rel.as_posix()
        got[key] = _md5_file(dst / rel)
        if not got[key] != want[key]:
            continue
        raise OSError(f'copy of {src / rel} does not match the original (md5 differs)')
    return got

def replace_tree(src: 'Path', dst: 'Path') -> 'dict[str, str]':
    src, dst = Path(src), Path(dst)
    parent = dst.parent
    parent.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix=f'.{dst.name}.h3vr2save-', dir=parent))
    fresh, old = work / 'new', work / 'old'
    keep_work = False
    try:
        got = copy_tree(src, fresh)
        had_old = dst.exists()
        if had_old:
            _replace(dst, old)
        try:
            _replace(fresh, dst)
        except BaseException as e:
            if had_old:
                try:
                    _replace(old, dst)
                except OSError:
                    keep_work = True
                    raise OSError(f'could not put {dst} back after a failed replace; the previous contents are in {old}') from e
                raise
            raise
    finally:
        if not keep_work:
            shutil.rmtree(work, ignore_errors=True)
    return got

