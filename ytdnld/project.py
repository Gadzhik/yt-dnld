"""Project model. Stored in <folder>/.yt-dnld.json so a folder can be moved to another computer."""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .config import IS_WINDOWS

PROJECT_FILE = ".yt-dnld.json"
DATA_DIR = ".yt-dnld"

# Default file name templates. Videos go into a sub-folder named after the channel / playlist,
# so several channels can share one project folder.
CHANNEL_TEMPLATE = "%(channel,uploader,playlist_uploader|Videos)s/%(upload_date>%Y-%m-%d)s - %(title)s [%(id)s].%(ext)s"
PLAYLIST_TEMPLATE = "%(playlist_title,playlist|Playlist)s/%(playlist_index)03d - %(title)s [%(id)s].%(ext)s"


@dataclass
class Source:
    url: str
    archive: str = ""  # own archive file (relative to the project folder); empty = project archive
    video_dir: str = ""  # own folder for videos; empty = project setting

    @property
    def kind(self) -> str:
        return source_kind(self.url)

    @property
    def host(self) -> str:
        return host_name(self.url)


@dataclass
class Project:
    folder: str
    name: str = ""
    sources: list[Source] = field(default_factory=list)
    mode: str = "builtin"  # builtin (yt-dnld downloads) | script (the project's own update script)
    archive: str = "archive.txt"
    extra_archives: list[str] = field(default_factory=list)  # more archives (e.g. one per sub-folder)
    video_dir: str = ""  # base folder for videos inside the project; empty = project folder itself
    output_template: str = ""  # empty = default template for the source type
    quality: int = 1080  # preferred (maximum) height; 0 = best available
    min_quality: int = 720  # at least this if available, else the best there is; 0 = no minimum
    subs_langs: str = "en,ru"
    embed_subs: bool = True
    embed_thumbnail: bool = True
    container: str = "mp4"
    media: str = "video"  # video | audio | both (the video plus an audio file made from it)
    audio_format: str = "m4a"  # m4a | mp3 | opus
    audio_dir: str = "Audio"  # folder for audio inside the project; empty = project folder itself
    sponsorblock: str = ""  # "" = off; "mark" = chapters for sponsor segments; "remove" = cut them out
    include_shorts: bool = False  # YouTube channels: also the Shorts tab
    include_streams: bool = False  # YouTube channels: also past live streams
    cookies_browser: str = ""  # "" = no cookies (auto-pick a browser on error), "none" = never
    extra_args: str = ""
    script_windows: str = ""
    script_linux: str = ""
    last_check: str = ""
    note: str = ""

    # ---------- paths ----------
    @property
    def path(self) -> Path:
        return Path(self.folder)

    @property
    def data_dir(self) -> Path:
        d = self.path / DATA_DIR
        d.mkdir(parents=True, exist_ok=True)
        return d

    def archive_for(self, src: Source | None) -> Path:
        rel = (src.archive if src and src.archive else "") or self.archive or "archive.txt"
        return self.path / rel

    def all_archives(self) -> list[Path]:
        seen, out = set(), []
        for p in ([self.archive_for(None)] + [self.archive_for(s) for s in self.sources]
                  + [self.path / a for a in self.extra_archives]):
            if p not in seen:
                seen.add(p)
                out.append(p)
        return out

    def template_for(self, src: Source) -> str:
        if self.output_template:
            return self.output_template
        return PLAYLIST_TEMPLATE if src.kind == "playlist" else CHANNEL_TEMPLATE

    @property
    def script(self) -> str:
        return self.script_windows if IS_WINDOWS else self.script_linux

    def video_dir_for(self, src: Source | None) -> Path:
        d = (src.video_dir if src and src.video_dir else "") or self.video_dir
        return self.path / d if d else self.path

    def audio_dir_for(self, src: Source | None) -> Path:
        d = self.path / self.audio_dir if self.audio_dir else self.path
        return d / src.video_dir if src and src.video_dir else d

    @property
    def active_sources(self) -> list[Source]:
        """Sources to check and download: the configured ones plus the Shorts / Live tabs of YouTube channels
        when enabled. Extra tabs share the archive and folder of their channel."""
        out: list[Source] = []
        for s in self.sources:
            out.append(s)
            base = channel_base(s.url) if s.kind == "channel" else ""
            if not base:
                continue
            for on, tab in ((self.include_shorts, "shorts"), (self.include_streams, "streams")):
                url = f"{base}/{tab}"
                if on and all(x.url != url for x in self.sources):
                    out.append(Source(url, s.archive, s.video_dir))
        return out

    @property
    def can_check(self) -> bool:
        return any(s.kind != "other" for s in self.sources)

    # ---------- persistence ----------
    def save(self) -> None:
        data = asdict(self)
        data.pop("folder")  # the folder is wherever the file lives
        (self.path / PROJECT_FILE).write_text(
            json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    @classmethod
    def load(cls, folder: str | Path) -> "Project":
        folder = Path(folder)
        data = json.loads((folder / PROJECT_FILE).read_text(encoding="utf-8"))
        data["sources"] = [Source(**{k: v for k, v in s.items() if k in Source.__dataclass_fields__})
                           for s in data.get("sources", [])]
        if "video_dir" not in data:
            data["video_dir"] = "videos"  # files written before the default changed
        if data.get("audio_only") and "media" not in data:  # 0.2.x: audio was saved next to videos
            data.update(media="audio", audio_format=data["audio_only"], audio_dir="")
        known = {k: v for k, v in data.items() if k in cls.__dataclass_fields__ and k != "folder"}
        p = cls(folder=str(folder), **known)
        if not p.name:
            p.name = folder.name
        return p

    @staticmethod
    def exists_in(folder: str | Path) -> bool:
        return (Path(folder) / PROJECT_FILE).exists()


# ---------- URLs ----------
_LIST_RE = re.compile(r"[?&]list=([\w-]+)")


def playlist_id(url: str) -> str | None:
    m = _LIST_RE.search(url)
    return m.group(1) if m else None


KNOWN_HOSTS = {
    "youtube.com": "YouTube", "youtu.be": "YouTube", "boosty.to": "Boosty", "vk.com": "VK", "vkvideo.ru": "VK Video",
    "rutube.ru": "Rutube", "vimeo.com": "Vimeo", "twitch.tv": "Twitch", "dzen.ru": "Dzen", "ok.ru": "OK",
    "dailymotion.com": "Dailymotion", "tiktok.com": "TikTok", "bilibili.com": "Bilibili", "kick.com": "Kick",
    "rumble.com": "Rumble", "odysee.com": "Odysee", "peertube": "PeerTube", "coursera.org": "Coursera",
    "udemy.com": "Udemy", "instagram.com": "Instagram", "x.com": "X", "twitter.com": "X", "facebook.com": "Facebook",
}


def _netloc(url: str) -> str:
    m = re.match(r"https?://([^/?#]+)", url.strip(), re.IGNORECASE)
    return m.group(1).lower().removeprefix("www.").removeprefix("m.") if m else ""


def channel_base(url: str) -> str:
    """https://www.youtube.com/@name/videos -> https://www.youtube.com/@name ("" if not a YouTube channel tab)."""
    m = re.match(r"^(https?://(?:www\.|m\.)?youtube\.com/(?:@[^/?#]+|channel/[^/?#]+|c/[^/?#]+|user/[^/?#]+))"
                 r"(?:/(?:videos|featured))?/?$", url.strip(), re.IGNORECASE)
    return m.group(1) if m else ""


def host_name(url: str) -> str:
    """Human-readable host name of a URL."""
    net = _netloc(url)
    if not net:
        return "—"
    for dom, name in KNOWN_HOSTS.items():
        if net == dom or net.endswith("." + dom) or dom in net:
            return name
    return net


def source_kind(url: str) -> str:
    """channel | playlist | video (YouTube), boosty, site (any other site, via yt-dlp), other (not a URL)."""
    u = url.lower()
    net = _netloc(url)
    if not net:
        return "other"
    if net.endswith("boosty.to"):
        return "boosty"
    if "youtube.com" not in u and "youtu.be" not in u:
        return "site"
    if "/playlist" in u or playlist_id(url):
        return "playlist"
    if "/watch" in u or "youtu.be/" in u or "/shorts/" in u:
        return "video"
    return "channel"


_CHANNEL_TABS = ("videos", "shorts", "streams", "live", "playlists", "podcasts", "releases", "featured")


def normalize_url(url: str) -> str:
    """YouTube channel without a tab -> its /videos tab; a video link with &list= -> the playlist link."""
    url = url.strip().strip('"\'')
    kind = source_kind(url)
    if kind == "playlist":
        pid = playlist_id(url)
        if pid:
            return f"https://www.youtube.com/playlist?list={pid}"
    if kind == "channel":
        base = url.split("?")[0].rstrip("/")
        if base.rsplit("/", 1)[-1].lower() not in _CHANNEL_TABS:
            base += "/videos"
        return base
    return url


def suggest_folder_name(url: str) -> str:
    pid = playlist_id(url)
    if pid:
        return pid
    m = re.search(r"youtube\.com/(@[\w.-]+|channel/[\w-]+|c/[\w.-]+|user/[\w.-]+)", url)
    if m:
        return m.group(1).split("/")[-1].lstrip("@")
    net = _netloc(url)
    if net:
        parts = [p for p in re.sub(r"https?://[^/]+", "", url).split("?")[0].split("/") if p]
        name = parts[0].lstrip("@") if parts else net.split(".")[0]
        return re.sub(r"[^\w.-]", "_", name) or "video"
    return "video"
