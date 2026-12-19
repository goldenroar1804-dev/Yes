from __future__ import annotations
import sys
from pathlib import Path

def smoke_test(out_path: 'str | None'=None) -> 'int':
    import tempfile
    from PySide6.QtCore import QSettings
    from PySide6.QtWidgets import QApplication
    from .backups.store import BackupStore
    from .ui.main_window import MainWindow, default_catalog_loader
    from .ui.settings import AppSettings
    def no_adb(*_args, **_kwargs):
        raise RuntimeError('adb is not used by the smoke test')

    app = QApplication.instance() or QApplication(sys.argv)
    catalog = default_catalog_loader(None)
    if not catalog.items:
        _say('catalog is empty', None, stream='stderr')
        return 1
    with tempfile.TemporaryDirectory(prefix='h3vr2save-smoke-') as tmp:
        settings = AppSettings(QSettings(str(Path(tmp) / 'settings.ini'), QSettings.Format.IniFormat))
        window = MainWindow(store=BackupStore(Path(tmp) / 'backups'), settings=settings, runner=no_adb, workdir=Path(tmp) / 'work')
        window.close()
        window.deleteLater()
    app.processEvents()
    _say('ok', out_path)
    return 0

def _say(text: 'str', out_path: 'str | None', stream: 'str'='stdout') -> 'None':
    if out_path:
        Path(out_path).write_text(text + '\n', encoding='utf-8')
        return
    target = getattr(sys, stream, None)
    if target is not None:
        print(text, file=target)

def main(argv: 'list[str] | None'=None) -> 'int':
    args = sys.argv[1:] if argv is None else argv
    for i, a in enumerate(args):
        if a == '--smoke-test':
            if i + 1 < len(args) and not args[i + 1].startswith('-'):
                return smoke_test(args[i + 1])
            return None(None)
        if not a.startswith('--smoke-test='):
            continue
        return smoke_test(a.split('=', 1)[1] or None)
    from PySide6.QtCore import QThreadPool, QTimer
    from PySide6.QtWidgets import QApplication
    from .ui.main_window import APP_NAME, MainWindow
    app = QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName('h3vr2save')
    app.setOrganizationName('H3VR2SaveEditor')
    app.setApplicationDisplayName(APP_NAME)
    window = MainWindow()
    window.show()
    QTimer.singleShot(0, window.refresh)
    code = app.exec()
    QThreadPool.globalInstance().waitForDone()
    return code

if __name__ == '__main__':
    sys.exit(main())
# WARNING: Decompyle incomplete
