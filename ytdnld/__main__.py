import os
import sys

SERVER_NAME = "yt-dnld-" + (os.environ.get("USERNAME") or os.environ.get("USER") or "user")


def _attach_std_streams() -> None:
    """A packaged Windows GUI app has no sys.stdout even when started with pipes: attach the real handles."""
    if sys.platform != "win32":
        return
    import ctypes
    import msvcrt
    for name, num in (("stdout", -11), ("stderr", -12)):
        if getattr(sys, name) is not None:
            continue
        h = ctypes.windll.kernel32.GetStdHandle(num)
        if h in (0, -1, None):
            continue
        try:
            fd = msvcrt.open_osfhandle(h, os.O_WRONLY)
            setattr(sys, name, open(fd, "w", encoding="utf-8", buffering=1))
        except OSError:
            pass


def _report_missing_libs(error: Exception) -> None:
    import shutil
    import subprocess
    msg = (f"yt-dnld cannot start: {error}\n"
           "Install your distribution's graphics libraries, e.g.\n"
           "  Ubuntu/Debian: sudo apt install libegl1 libgl1 libxkbcommon-x11-0 libxcb-cursor0\n"
           "  Fedora: sudo dnf install mesa-libEGL mesa-libGL libxkbcommon-x11 xcb-util-cursor\n"
           "  openSUSE: sudo zypper install Mesa-libEGL1 libxkbcommon-x11-0 libxcb-cursor0\n"
           "  Arch: sudo pacman -S libglvnd libxkbcommon-x11 xcb-util-cursor")
    print(msg, file=sys.stderr)
    if shutil.which("notify-send"):  # started from a launcher: no terminal to show the message
        subprocess.run(["notify-send", "-a", "yt-dnld", "yt-dnld cannot start", msg], check=False)


def _restore_child_env() -> None:
    """Packaged Linux app: the PyInstaller bootloader points LD_LIBRARY_PATH at its own bundled libraries
    (an older libcrypto, libssl, ...). Every program we start would inherit it, and the system yt-dlp, ffmpeg
    or video player would then load those instead of the system's own and fail, e.g.
    "libcrypto.so.3: version `OPENSSL_3.3.0' not found". Put back the value from before the bootloader.
    Our own process is unaffected: the dynamic loader reads LD_LIBRARY_PATH only at startup."""
    if not getattr(sys, "frozen", False) or sys.platform in ("win32", "darwin"):
        return
    for var in ("LD_LIBRARY_PATH",):
        orig = os.environ.pop(var + "_ORIG", None)
        if orig:
            os.environ[var] = orig
        else:
            os.environ.pop(var, None)


def main() -> int:
    _restore_child_env()
    if len(sys.argv) > 1 and sys.argv[1] == "--boosty":
        # Packaged app: `yt-dnld --boosty list URL` is the Boosty lister (python -m ytdnld.boosty in source form).
        _attach_std_streams()
        from .boosty import main as boosty_main
        return boosty_main(sys.argv[2:])

    minimized = "--minimized" in sys.argv
    argv = [a for a in sys.argv if a != "--minimized"]

    try:
        from PySide6.QtCore import QLockFile
        from PySide6.QtNetwork import QLocalServer, QLocalSocket
        from PySide6.QtWidgets import QApplication, QMessageBox
    except ImportError as e:  # Linux without the graphics libraries Qt needs (e.g. libEGL)
        _report_missing_libs(e)
        return 1

    from .config import IS_WINDOWS, Settings, config_dir
    from .i18n import set_language, tr
    from .platform_info import refresh_path
    from .ui.common import app_icon
    from .ui.main_window import MainWindow

    if IS_WINDOWS:
        # Own taskbar identity, so Windows shows our icon instead of python's.
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("yt-dnld.app")
        except Exception:
            pass

    refresh_path()
    settings = Settings.load()
    set_language(settings.language)

    app = QApplication(argv)
    app.setApplicationName("yt-dnld")
    app.setDesktopFileName("yt-dnld")
    app.setWindowIcon(app_icon())
    app.setQuitOnLastWindowClosed(False)  # the app may live in the tray without a window

    # Only one instance: two would overwrite each other's project list. A second start shows the first window.
    lock = QLockFile(str(config_dir() / "yt-dnld.lock"))
    lock.setStaleLockTime(0)
    if not lock.tryLock(100):
        sock = QLocalSocket()
        sock.connectToServer(SERVER_NAME)
        if sock.waitForConnected(1000):
            sock.write(b"show\n")
            sock.waitForBytesWritten(1000)
            sock.disconnectFromServer()
            return 0
        QMessageBox.information(None, "yt-dnld", tr("yt-dnld is already running — switch to its window."))
        return 0

    w = MainWindow(settings)
    w.restore_geometry()
    server = QLocalServer()
    QLocalServer.removeServer(SERVER_NAME)
    if server.listen(SERVER_NAME):
        def on_connection():
            c = server.nextPendingConnection()
            if c:
                c.readyRead.connect(lambda: (c.readAll(), w.show_window()))
        server.newConnection.connect(on_connection)

    if not (minimized and w.tray):
        w.show()
    code = app.exec()
    server.close()
    lock.unlock()
    return code


if __name__ == "__main__":
    sys.exit(main())
