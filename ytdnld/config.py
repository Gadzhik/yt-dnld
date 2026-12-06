"""Global settings and the list of projects."""
from __future__ import annotations

import json
import os
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

IS_WINDOWS = sys.platform.startswith("win")

# Order in which browsers are tried for cookies: Firefox first, yt-dlp reads its cookies most reliably.
DEFAULT_BROWSERS = ["firefox", "chrome", "chromium", "edge", "brave", "vivaldi", "opera"]


def config_dir() -> Path:
    if IS_WINDOWS:
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    d = base / "yt-dnld"
    d.mkdir(parents=True, exist_ok=True)
    return d


@dataclass
class Settings:
    projects: list[str] = field(default_factory=list)  # project folders
    max_parallel: int = 2
    cookies_fallback: bool = True
    cookie_browsers: list[str] = field(default_factory=lambda: list(DEFAULT_BROWSERS))
    default_quality: int = 1080
    default_min_quality: int = 720
    default_subs: str = "en,ru"
    ytdlp_path: str = "yt-dlp"
    window_geometry: str = ""
    language: str = "en"
    # automatic checks and the tray
    auto_check_hours: int = 6  # 0 = off
    auto_paused: bool = False
    last_auto_check: str = ""
    auto_download: str = "off"  # off | always | window
    download_window: str = "01:00-07:00"
    close_to_tray: bool = True
    # notifications
    notify_desktop: bool = True
    ntfy_url: str = ""  # full topic URL, e.g. https://ntfy.sh/my-videos
    telegram_token: str = ""
    telegram_chat: str = ""

    @classmethod
    def load(cls, path: Path | None = None) -> "Settings":
        path = path or config_dir() / "settings.json"
        s = cls()
        if path.exists():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                for k, v in data.items():
                    if hasattr(s, k):
                        setattr(s, k, v)
            except (OSError, ValueError):
                pass
        s._path = path
        return s

    def save(self) -> None:
        path = getattr(self, "_path", None) or config_dir() / "settings.json"
        tmp = path.with_suffix(".tmp")  # atomic write: a crash cannot corrupt the file
        tmp.write_text(json.dumps(asdict(self), ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, path)

    def add_project(self, folder: Path) -> None:
        p = str(Path(folder).resolve())
        if not any(_same(p, x) for x in self.projects):
            self.projects.append(p)

    def remove_project(self, folder: Path) -> None:
        p = str(Path(folder).resolve())
        self.projects = [x for x in self.projects if not _same(p, x)]


def _same(a: str, b: str) -> bool:
    return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))
