import json
import os
import re
from pathlib import Path
from kivy.utils import platform
from h3vr2save.devices.saf_cache import replace_cache_slot, prune_cache_slots
STATE_FILE = Path('/sdcard/Download/H3VR2SaveEditor_Backups/.saf_uri.json')
CACHE_ROOT = Path('/sdcard/Download/.h3vr2_saf_cache')
INITIAL_DOC_ID = 'primary:Android/data/com.rustltd.h3vr2/files/SaveData'
REQ_CODE = 4242

def get_saved_uri() -> str | None:
    try:
        if STATE_FILE.exists():
            state = json.loads(STATE_FILE.read_text(encoding='utf-8'))
            uri = state.get('uri') if isinstance(state, dict) else None
            return uri if isinstance(uri, str) and uri else None
    except Exception:
        pass

def _save_uri(uri_str: str):
    if not isinstance(uri_str, str) or not uri_str:
        raise ValueError('SAF URI must be a non-empty string')
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    temporary = STATE_FILE.with_name(STATE_FILE.name + '.tmp')
    try:
        temporary.write_text(json.dumps({'uri': uri_str}), encoding='utf-8')
        os.replace(temporary, STATE_FILE)
    finally:
        temporary.unlink(missing_ok=True)

def launch_quest_folder_picker(on_picked, on_error=None):
    if platform != 'android':
        return False
    from jnius import autoclass
    from android import activity
    Intent = autoclass('android.content.Intent')
    DocumentsContract = autoclass('android.provider.DocumentsContract')
    PA = autoclass('org.kivy.android.PythonActivity')
    def _on_result(req, res, data):
        if req != REQ_CODE:
            return
        activity.unbind(on_activity_result=_on_result)
        if res == -1 and data is not None:
            uri = data.getData()
            if uri is not None:
                flags = data.getFlags() & (
                    Intent.FLAG_GRANT_READ_URI_PERMISSION
                    | Intent.FLAG_GRANT_WRITE_URI_PERMISSION
                )
                required = (
                    Intent.FLAG_GRANT_READ_URI_PERMISSION
                    | Intent.FLAG_GRANT_WRITE_URI_PERMISSION
                )
                try:
                    if flags & required != required:
                        raise PermissionError(
                            'Quest folder selection must grant both read and write access.'
                        )
                    PA.mActivity.getContentResolver().takePersistableUriPermission(uri, flags)
                    _save_uri(uri.toString())
                    on_picked(uri.toString())
                except Exception as err:
                    if on_error is not None:
                        on_error(str(err))

    activity.bind(on_activity_result=_on_result)
    intent = Intent(Intent.ACTION_OPEN_DOCUMENT_TREE)
    intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_GRANT_WRITE_URI_PERMISSION | Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION)
    try:
        hint = DocumentsContract.buildDocumentUri('com.android.externalstorage.documents', INITIAL_DOC_ID)
        intent.putExtra('android.provider.extra.INITIAL_URI', hint)
    except Exception:
        pass
    PA.mActivity.startActivityForResult(intent, REQ_CODE)
    return True

def _list_children(cr, tree_uri, parent_doc_id):
    from jnius import autoclass
    DC = autoclass('android.provider.DocumentsContract')
    children_uri = DC.buildChildDocumentsUriUsingTree(tree_uri, parent_doc_id)
    cols = ['document_id', '_display_name', 'mime_type']
    cur = cr.query(children_uri, cols, None, None, None)
    out = []
    if cur is not None:
        while cur.moveToNext():
            out.append((cur.getString(0), cur.getString(1), cur.getString(2)))
        cur.close()
    return out

def _slot_for_document_name(name: str, inherited: str | None = None) -> str | None:
    if isinstance(name, str) and re.fullmatch(r'Profile[0-9]+', name):
        return name
    return inherited


def _find_profile_docs(cr, tree_uri, doc_id, profile_slot=None, depth=0):
    if depth > 5:
        return {}
    leaf = doc_id.rsplit('/', 1)[-1]
    profile_slot = _slot_for_document_name(leaf, profile_slot)
    if leaf == 'footlong.base':
        if profile_slot is None:
            parent = doc_id.rsplit('/', 2)[-2] if '/' in doc_id else ''
            profile_slot = _slot_for_document_name(parent, 'Profile0')
        return {profile_slot: doc_id}
    kids = _list_children(cr, tree_uri, doc_id)
    found = {}
    for cid, cname, cmime in kids:
        if cmime != 'vnd.android.document/directory':
            continue
        child_slot = _slot_for_document_name(cname, profile_slot)
        if cname == 'footlong.base':
            slot = profile_slot or 'Profile0'
            found[slot] = cid
        else:
            found.update(_find_profile_docs(cr, tree_uri, cid, child_slot, depth + 1))
    return found

def pull_saf_to_cache() -> tuple[Path | None, str]:
    uri_str = get_saved_uri()
    if not uri_str or platform != 'android':
        return (None, 'No SAF folder selected yet')
    try:
        from jnius import autoclass
        Uri = autoclass('android.net.Uri')
        DC = autoclass('android.provider.DocumentsContract')
        PA = autoclass('org.kivy.android.PythonActivity')
        cr = PA.mActivity.getContentResolver()
        tree_uri = Uri.parse(uri_str)
        root_id = DC.getTreeDocumentId(tree_uri)
        bases = _find_profile_docs(cr, tree_uri, root_id)
        if not bases:
            return None, f'SAF connected ({root_id}), but no footlong.base found inside'
        CACHE_ROOT.mkdir(parents=True, exist_ok=True)
        total = 0
        active_slots = set()
        for slot, base_id in bases.items():
            slot_files = {}
            for fid, fname, _ in _list_children(cr, tree_uri, base_id):
                if fname and fname.endswith('.json.gz'):
                    furi = DC.buildDocumentUriUsingTree(tree_uri, fid)
                    inp = cr.openInputStream(furi)
                    try:
                        data = bytearray()
                        buf = bytearray(8192)
                        while True:
                            n = inp.read(buf)
                            if n <= 0:
                                break
                            data.extend(buf[:n])
                    finally:
                        inp.close()
                    slot_files[fname] = bytes(data)
            replace_cache_slot(CACHE_ROOT, slot, slot_files)
            if slot_files:
                active_slots.add(slot)
            total += len(slot_files)
        prune_cache_slots(CACHE_ROOT, active_slots)
        if not active_slots:
            return None, f'SAF connected ({root_id}), but no profile save files were found'
        return CACHE_ROOT, f'SAF synced {len(active_slots)} profile(s) ({total} files)'
    except Exception as err:
        return None, f'SAF sync error: {err}'

def push_cache_slot_to_saf(slot: str) -> tuple[bool, str]:
    uri_str = get_saved_uri()
    if not uri_str or platform != 'android':
        return (False, 'No SAF URI')
    local_base = CACHE_ROOT / slot / 'footlong.base'
    if not local_base.is_dir():
        return (False, 'No cached slot')
    try:
        from jnius import autoclass
        Uri = autoclass('android.net.Uri')
        DC = autoclass('android.provider.DocumentsContract')
        PA = autoclass('org.kivy.android.PythonActivity')
        cr = PA.mActivity.getContentResolver()
        tree_uri = Uri.parse(uri_str)
        root_id = DC.getTreeDocumentId(tree_uri)
        bases = _find_profile_docs(cr, tree_uri, root_id)
        base_id = bases.get(slot)
        if not base_id:
            return False, f'{slot}/footlong.base not found in SAF tree'
        base_uri = DC.buildDocumentUriUsingTree(tree_uri, base_id)
    except Exception as err:
        return False, f'SAF write error: {err}'
    try:
        existing = {cname: cid for cid, cname, _ in _list_children(cr, tree_uri, base_id)}
        local_files = {p.name: p.read_bytes() for p in local_base.glob('*.json.gz')}
        if not local_files:
            return False, 'Refusing to sync an empty profile cache'
        expected_names = set(local_files)
        for name, payload in local_files.items():
            if name in existing:
                furi = DC.buildDocumentUriUsingTree(tree_uri, existing[name])
            else:
                furi = DC.createDocument(cr, base_uri, 'application/gzip', name)
            out = cr.openOutputStream(furi, 'wt')
            if out is None:
                return False, f'Could not open {name} for writing'
            try:
                out.write(payload)
                out.flush()
            finally:
                out.close()

            inp = cr.openInputStream(furi)
            if inp is None:
                return False, f'Could not verify {name} after writing'
            try:
                actual = bytearray()
                buf = bytearray(8192)
                while True:
                    count = inp.read(buf)
                    if count <= 0:
                        break
                    actual.extend(buf[:count])
            finally:
                inp.close()
            if bytes(actual) != payload:
                return False, f'Quest verification failed for {name}; do not launch the game'
        # Only after every replacement file has been read back and verified,
        # remove obsolete save documents (needed for exact backup restores).
        for name, document_id in existing.items():
            if name.endswith('.json.gz') and name not in expected_names:
                stale_uri = DC.buildDocumentUriUsingTree(tree_uri, document_id)
                if not DC.deleteDocument(cr, stale_uri):
                    return False, f'Could not remove obsolete save file {name}'
        return (True, 'Wrote and verified the complete profile in Quest Android/data.')

    except Exception as err:
        return False, f'SAF write error: {err}'

