"""Shared UI helpers."""
from __future__ import annotations

import subprocess
import sys
import webbrowser
from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices, QIcon

RESOURCES = Path(__file__).resolve().parents[1] / "resources"


def app_icon() -> QIcon:
    icon = QIcon(str(RESOURCES / "icon.svg"))
    if icon.isNull() or not icon.availableSizes():
        icon = QIcon(str(RESOURCES / "icon.png"))
    return icon


def open_path(path: str | Path) -> None:
    QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))


def reveal_file(path: str | Path) -> None:
    p = Path(path)
    if sys.platform.startswith("win") and p.exists():
        subprocess.Popen(["explorer", "/select,", str(p)])
    else:
        open_path(p.parent if p.is_file() else p)


def open_video_page(video_id: str, url: str = "") -> None:
    webbrowser.open(url if url.startswith("http") else f"https://www.youtube.com/watch?v={video_id}")


def min_qualities():
    from ..i18n import tr
    return [(0, tr("No minimum")), (360, "360p"), (480, "480p"), (720, "720p"), (1080, "1080p")]


def qualities():
    from ..i18n import tr
    return [(0, tr("Best")), (2160, "2160p (4K)"), (1440, "1440p"), (1080, "1080p"), (720, "720p"), (480, "480p"),
            (360, "360p")]
