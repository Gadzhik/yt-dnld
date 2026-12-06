"""Start yt-dnld (minimized to the tray) when the user logs in.

Windows: a shortcut in the Startup folder. Linux: ~/.config/autostart/yt-dnld.desktop (XDG autostart,
used by GNOME, KDE, Xfce, … and by Hyprland sessions started with uwsm).
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from .config import IS_WINDOWS

ROOT = Path(__file__).resolve().parents[1]
ARG = "--minimized"


def frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def launch_command() -> tuple[str, list[str], str]:
    """(program, arguments, working folder) that start this installation of yt-dnld."""
    if frozen():
        exe = os.environ.get("APPIMAGE") or sys.executable  # inside an AppImage: the AppImage file itself
        return exe, [ARG], str(Path(exe).parent)
    if IS_WINDOWS:
        pyw = Path(sys.executable).with_name("pythonw.exe")
        return str(pyw if pyw.exists() else Path(sys.executable)), ["-m", "ytdnld", ARG], str(ROOT)
    if str(ROOT).startswith("/usr/"):  # installed as a package (AUR): use its launcher
        import shutil
        exe = shutil.which("yt-dnld")
        if exe:
            return exe, [ARG], str(Path.home())
    sh = ROOT / "yt-dnld.sh"
    if sh.exists():
        return str(sh), [ARG], str(ROOT)
    return sys.executable, ["-m", "ytdnld", ARG], str(ROOT)


def _windows_link() -> Path:
    appdata = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
    return appdata / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup" / "yt-dnld.lnk"


def _linux_entry() -> Path:
    cfg = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return cfg / "autostart" / "yt-dnld.desktop"


def entry_path() -> Path:
    return _windows_link() if IS_WINDOWS else _linux_entry()


def is_enabled() -> bool:
    return entry_path().exists()


def _icon() -> Path:
    base = Path(getattr(sys, "_MEIPASS", ROOT))
    return base / "ytdnld" / "resources" / ("icon.ico" if IS_WINDOWS else "icon.png")


def _ps_quote(s: str) -> str:
    return "'" + s.replace("'", "''") + "'"


def set_enabled(enabled: bool) -> None:
    """Create or remove the autostart entry. Raises OSError on failure."""
    path = entry_path()
    if not enabled:
        path.unlink(missing_ok=True)
        return
    prog, args, cwd = launch_command()
    path.parent.mkdir(parents=True, exist_ok=True)
    if IS_WINDOWS:
        script = (
            "$s = (New-Object -ComObject WScript.Shell).CreateShortcut(" + _ps_quote(str(path)) + ");"
            "$s.TargetPath = " + _ps_quote(prog) + ";"
            "$s.Arguments = " + _ps_quote(subprocess.list2cmdline(args)) + ";"
            "$s.WorkingDirectory = " + _ps_quote(cwd) + ";"
            "$s.IconLocation = " + _ps_quote(str(_icon())) + ";"
            "$s.WindowStyle = 7;"
            "$s.Save()")
        r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
                           capture_output=True, text=True, timeout=30,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if r.returncode != 0 or not path.exists():
            raise OSError(r.stderr.strip() or "could not create the startup shortcut")
        return
    exec_line = " ".join(_desktop_quote(x) for x in [prog, *args])
    path.write_text(
        "[Desktop Entry]\nType=Application\nName=yt-dnld\n"
        "Comment=Check channels and playlists for new videos\n"
        f"Exec={exec_line}\nPath={cwd}\nIcon={_icon()}\nTerminal=false\n"
        "X-GNOME-Autostart-enabled=true\n", encoding="utf-8")


def _desktop_quote(s: str) -> str:
    if any(c in s for c in ' \t"\'\\$`'):
        return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("$", "\\$").replace("`", "\\`") + '"'
    return s
