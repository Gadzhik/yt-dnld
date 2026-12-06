import sys


def main() -> int:
    from PySide6.QtCore import QLockFile
    from PySide6.QtWidgets import QApplication, QMessageBox

    from .config import IS_WINDOWS, Settings, config_dir
    from .i18n import set_language, tr
    from .ui.common import app_icon
    from .ui.main_window import MainWindow

    if IS_WINDOWS:
        # Own taskbar identity, so Windows shows our icon instead of python's.
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("yt-dnld.app")
        except Exception:
            pass

    settings = Settings.load()
    set_language(settings.language)

    app = QApplication(sys.argv)
    app.setApplicationName("yt-dnld")
    app.setDesktopFileName("yt-dnld")
    app.setWindowIcon(app_icon())
    # Only one instance: two would overwrite each other's project list.
    lock = QLockFile(str(config_dir() / "yt-dnld.lock"))
    lock.setStaleLockTime(0)
    if not lock.tryLock(100):
        QMessageBox.information(None, "yt-dnld", tr("yt-dnld is already running — switch to its window."))
        return 0
    w = MainWindow(settings)
    w.restore_geometry()
    w.show()
    code = app.exec()
    lock.unlock()
    return code


if __name__ == "__main__":
    sys.exit(main())
