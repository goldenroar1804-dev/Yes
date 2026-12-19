from os.path import join, dirname
from pathlib import Path
import sys
import tempfile
import traceback

sys.path.append(join(dirname(__file__), '_applibs'))

def _save_uncaught_startup_error(exc_type, exc_value, exc_tb):
    details = ''.join(traceback.format_exception(exc_type, exc_value, exc_tb))
    # Try shared Download first, then the app's writable temporary directory.
    for candidate in (
        Path('/sdcard/Download/H3VR2SaveEditor_Backups/startup_crash.log'),
        Path(tempfile.gettempdir()) / 'H3VR2SaveEditor_startup_crash.log',
    ):
        try:
            candidate.parent.mkdir(parents=True, exist_ok=True)
            candidate.write_text(details, encoding='utf-8')
            break
        except Exception:
            continue
    try:
        sys.__stderr__.write(details)
        sys.__stderr__.flush()
    except Exception:
        pass

sys.excepthook = _save_uncaught_startup_error
