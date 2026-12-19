from __future__ import annotations
import copy
import gzip
import json
import os
import shutil
import tempfile
from pathlib import Path
from .errors import NotWritableError, ProfileNotFoundError
WRITABLE: 'frozenset[str]' = frozenset({'Flags', 'Stores', 'VendOS', 'Economy', 'Inventory', 'Experience'})
SUBDIR = 'footlong.base'
SUFFIX = '.json.gz'

class Profile:
    def __init__(self, raw: 'dict[str, bytes]'):
        self._raw = raw
        self._parsed = {}
        self._orig = {}
        self._dirty = set()

    @classmethod
    def load(cls, folder: 'Path') -> "'Profile'":
        base = Path(folder) / SUBDIR
        files = sorted(base.glob('*' + SUFFIX)) if base.is_dir() else []
        if not files:
            raise ProfileNotFoundError(f'No profile data found: {base} is missing or has no {SUFFIX} files')
        raw = {f.name[:-len(SUFFIX)]: f.read_bytes() for f in files}
        return cls(raw)

    def names(self) -> 'list[str]':
        return list(self._raw)

    def _envelope(self, name: 'str') -> 'dict':
        if name not in self._parsed:
            env = json.loads(gzip.decompress(self._raw[name]).decode('utf-8'))
            self._parsed[name] = env
            if isinstance(env, dict) and 'Data' in env:
                self._orig[name] = copy.deepcopy(env['Data'])
        return self._parsed[name]

    def data(self, name: 'str') -> 'dict':
        return copy.deepcopy(self._envelope(name)['Data'])

    def set_data(self, name: 'str', data: 'dict') -> 'None':
        if name not in WRITABLE:
            raise NotWritableError(f'{name} is not editable')
        if name not in self._raw:
            raise KeyError(name)
        self._envelope(name)['Data']
        if self._orig[name] == data:
            self._envelope(name)['Data'] = copy.deepcopy(self._orig[name])
            self._dirty.discard(name)
            return
        self._envelope(name)['Data'] = copy.deepcopy(data)
        self._dirty.add(name)

    def dirty(self) -> 'set[str]':
        return set(self._dirty)

    def base_bytes(self, name: 'str') -> 'bytes':
        return self._raw[name]

    def write(self, folder: 'Path') -> 'list[Path]':
        folder = Path(folder)
        base = folder / SUBDIR
        blobs = {}
        for name in sorted(self._dirty):
            text = json.dumps(self._envelope(name), separators=(',', ':'), ensure_ascii=False, allow_nan=False)
            blobs[base / (name + SUFFIX)] = gzip.compress(text.encode('utf-8'), mtime=0)
        if not blobs:
            return []

        base.mkdir(parents=True, exist_ok=True)
        # Keep staged files alive until every replacement has completed. The
        # stage directory is a sibling of the profile so os.replace stays on
        # the same filesystem and can be atomic.
        stage = Path(tempfile.mkdtemp(prefix='.h3vr2save-write-', dir=folder.resolve().parent))
        staged = []
        previous = {}
        replaced = []
        try:
            for i, (path, blob) in enumerate(blobs.items()):
                tmp = stage / f'{i}.tmp'
                tmp.write_bytes(blob)
                staged.append((tmp, path))
                previous[path] = path.read_bytes() if path.exists() else None

            try:
                for tmp, path in staged:
                    os.replace(tmp, path)
                    replaced.append(path)
            except BaseException as write_error:
                rollback_errors = []
                for i, path in enumerate(reversed(replaced)):
                    try:
                        self._restore(path, previous[path], stage / f'{i}.restore')
                    except OSError as rollback_error:
                        rollback_errors.append(f'{path}: {rollback_error}')
                if rollback_errors:
                    raise OSError(
                        'Profile write failed and rollback was incomplete: '
                        + '; '.join(rollback_errors)
                    ) from write_error
                raise

            for path, blob in blobs.items():
                name = path.name[:-len(SUFFIX)]
                self._raw[name] = blob
                self._orig[name] = copy.deepcopy(self._envelope(name)['Data'])
            self._dirty.clear()
            return list(blobs)
        finally:
            shutil.rmtree(stage, ignore_errors=True)

    @staticmethod
    def _restore(path: 'Path', old: 'bytes | None', tmp: 'Path') -> 'None':
        try:
            if old is None:
                path.unlink(missing_ok=True)
            else:
                tmp.write_bytes(old)
                os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)
