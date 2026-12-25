"""Shared UI helpers."""
from __future__ import annotations

import subprocess
import sys
import webbrowser
from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices, QIcon
from PySide6.QtWidgets import QInputDialog

from ..i18n import tr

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
    return [(0, tr("No minimum")), (360, "360p"), (480, "480p"), (720, "720p"), (1080, "1080p")]


def qualities():
    return [(0, tr("Best")), (2160, "2160p (4K)"), (1440, "1440p"), (1080, "1080p"), (720, "720p"), (480, "480p"),
            (360, "360p")]


def audio_formats() -> list[tuple[str, str]]:
    return [("m4a", "m4a (AAC)"), ("mp3", "mp3"), ("opus", "opus")]


def ask_audio_format(parent, project, count_text: str) -> str:
    """Format chosen for a conversion, or "" if cancelled."""
    items = audio_formats()
    labels = [label for _f, label in items]
    current = next((i for i, (f, _l) in enumerate(items) if f == project.audio_format), 0)
    where = str(project.audio_dir_for(None))
    label, ok = QInputDialog.getItem(
        parent, tr("Convert to audio"),
        count_text + "\n" + tr("Audio files are saved to {dir}. The videos stay as they are.", dir=where)
        + "\n\n" + tr("Audio format:"), labels, current, False)
    return items[labels.index(label)][0] if ok else ""
