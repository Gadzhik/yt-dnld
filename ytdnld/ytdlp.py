"""yt-dlp command lines, output parsing, error classification, browser detection for cookies."""
from __future__ import annotations

import os
import re
import shlex
import shutil
import sys
from pathlib import Path

from .config import IS_WINDOWS
from .platform_info import refresh_path

SEP = "\t"
LIST_FIELDS = ("id", "title", "upload_date", "playlist", "index", "url")
LIST_TEMPLATE = SEP.join(["%(id)s", "%(title)s", "%(upload_date)s", "%(playlist_title)s", "%(playlist_index)s",
                          "%(url)s"])
DONE_TEMPLATE = SEP.join(["%(id)s", "%(title)s", "%(upload_date)s", "%(filepath)s"])
PROGRESS_PREFIX = "[dl]"
PROGRESS_TEMPLATE = ("download:" + PROGRESS_PREFIX
                     + "%(progress._percent_str)s|%(progress._speed_str)s|%(progress._eta_str)s|%(info.title)s")

COMMON = [
    "--encoding", "utf-8", "--newline", "--color", "never",
    "--ignore-errors", "--retries", "20", "--fragment-retries", "20",
    "--sleep-requests", "1",
]
DOWNLOAD_COMMON = [
    "--continue", "--no-overwrites", "--windows-filenames",
    "--concurrent-fragments", "4", "--sleep-interval", "3", "--max-sleep-interval", "8",
    "--embed-metadata", "--embed-chapters",
]


def ytdlp_exe(configured: str = "yt-dlp") -> str:
    return find_tool(configured) or configured


def find_tool(name: str) -> str | None:
    exe = shutil.which(name)
    if exe is None:  # installed or moved since the start
        refresh_path()
        exe = shutil.which(name)
    return exe


def ffmpeg_available() -> bool:
    return find_tool("ffmpeg") is not None


def cookie_args(browser: str | None) -> list[str]:
    return ["--cookies-from-browser", browser] if browser and browser != "none" else []


def list_args(url: str, browser: str | None = None) -> list[str]:
    return [*COMMON, "--flat-playlist", "--print", LIST_TEMPLATE, *cookie_args(browser), url]


def list_command(src, browser: str | None, exe: str) -> tuple[str, list[str]]:
    """Command that lists a source's videos: Boosty uses our own module, everything else yt-dlp."""
    if src.kind == "boosty":
        cmd = ["list", src.url, *cookie_args(browser)]
        if getattr(sys, "frozen", False):  # packaged app (exe/AppImage): the app itself runs the lister
            return sys.executable, ["--boosty", *cmd]
        return sys.executable, ["-m", "ytdnld.boosty", *cmd]
    return exe, list_args(src.url, browser)


def parse_list_line(line: str) -> dict | None:
    parts = line.rstrip("\r\n").split(SEP)
    if len(parts) == len(LIST_FIELDS) - 1:
        parts.append("")
    if len(parts) != len(LIST_FIELDS) or not re.fullmatch(r"[^\s/]{2,}", parts[0]) or parts[0] == "NA":
        return None
    d = dict(zip(LIST_FIELDS, parts))
    return {k: ("" if v in ("NA", "None") else v) for k, v in d.items()}


# SponsorBlock categories cut out with "remove": paid promotion, self-promotion, "like and subscribe".
SPONSORBLOCK_REMOVE = "sponsor,selfpromo,interaction"


# Audio: prefer a track that already has the wanted codec, so it is saved without re-encoding.
AUDIO_FORMAT = {"m4a": "ba[acodec^=mp4a]/ba/b", "opus": "ba[acodec=opus]/ba/b", "mp3": "ba/b"}
AUDIO_QUALITY = {"m4a": "160K", "opus": "128K", "mp3": "0"}  # used only when re-encoding is needed


def audio_args(src, fmt: str) -> list[str]:
    """Extract audio; player tags: channel = artist, playlist = album, position in the playlist = track."""
    a = ["-f", AUDIO_FORMAT[fmt], "-x", "--audio-format", fmt, "--audio-quality", AUDIO_QUALITY[fmt],
         "--parse-metadata", "%(artist,channel,uploader|)s:(?P<meta_artist>.+)"]
    if src.kind == "playlist":
        a += ["--parse-metadata", "%(playlist_title,playlist|)s:(?P<meta_album>.+)",
              "--parse-metadata", r"%(playlist_index|)s:(?P<meta_track>\d+)"]
    else:
        a += ["--parse-metadata", "%(channel,uploader|)s:(?P<meta_album>.+)"]
    return a


def download_args(project, src, done_file: Path, browser: str | None = None,
                  only: list[dict] | None = None, batch_file: Path | None = None,
                  exclude: list[str] | None = None, audio: str = "") -> list[str]:
    """Download command for one source. only = selected videos [{id, index, url}].
    audio = audio format for this download; empty = what the project says."""
    a = [*COMMON, *DOWNLOAD_COMMON]
    audio = audio or (project.audio_format if project.media == "audio" else "")
    if audio:
        a += audio_args(src, audio)
    else:
        a += ["-f", format_selector(project.quality, project.min_quality),
              "--merge-output-format", project.container or "mp4"]
        sort = []
        if project.quality:
            sort.append(f"res:{project.quality}")
        if (project.container or "mp4") == "mp4":
            sort += ["vcodec:h264", "acodec:m4a"]
        if sort:
            a += ["-S", ",".join(sort)]
    sb = getattr(project, "sponsorblock", "")
    if sb == "mark":
        a += ["--sponsorblock-mark", "all"]
    elif sb == "remove":
        a += ["--sponsorblock-remove", SPONSORBLOCK_REMOVE]
    if project.subs_langs.strip() and not audio:
        a += ["--write-subs", "--write-auto-subs", "--sub-langs", project.subs_langs.strip(),
              "--extractor-args", "youtube:skip=translated_subs",
              "--convert-subs", "srt", "--sleep-subtitles", "2"]
        if project.embed_subs:
            a.append("--embed-subs")
    if project.embed_thumbnail:
        a.append("--embed-thumbnail")
    a += ["--download-archive", str(project.archive_for(src))]
    a += ["-P", str(project.audio_dir_for(src) if audio else project.video_dir_for(src))]
    a += ["-o", project.template_for(src)]
    a += ["--progress-template", PROGRESS_TEMPLATE]
    a += ["--print-to-file", "after_move:" + DONE_TEMPLATE, str(done_file)]
    a += cookie_args(browser)
    if project.extra_args.strip():
        a += shlex.split(project.extra_args, posix=not IS_WINDOWS)
    if only:
        if batch_file is not None:
            # Download by direct links (several videos of one Boosty post share one link).
            urls = dict.fromkeys(video_url(v) for v in only)
            batch_file.write_text("\n".join(urls) + "\n", encoding="utf-8")
            return [*a, "-a", str(batch_file)]
        idx = [str(v["index"]) for v in only if str(v.get("index", "")).isdigit()]
        if idx:
            a += ["-I", ",".join(idx)]
        for v in only:  # guard against shifted positions: only these IDs
            a += ["--match-filters", f"id={v['id']}"]
    elif exclude:  # videos marked "skip"
        a += ["--match-filters", " & ".join(f"id!={x}" for x in exclude)]
    a.append(src.url)
    return a


def format_selector(quality: int, min_quality: int) -> str:
    """At least min_quality: first the best within [min, quality] (order comes from -S res:quality),
    otherwise the smallest above quality; if the video has nothing at min_quality or higher,
    the best there is (e.g. 480p)."""
    m = min(min_quality, quality) if quality and min_quality else min_quality
    if not m:
        return "bv*+ba/b"
    return f"bv*[height>={m}]+ba/b[height>={m}]/bv*+ba/b"


def video_url(item: dict) -> str:
    url = item.get("url") or ""
    if url.startswith("http"):
        return url
    return f"https://www.youtube.com/watch?v={item['id']}"


def use_batch(src, template: str) -> bool:
    """Selected videos are downloaded by direct link, except YouTube playlists numbered in the file name."""
    return not (src.kind == "playlist" and template_uses_playlist(template))


def template_uses_playlist(template: str) -> bool:
    return "playlist" in template


# ---------- output parsing ----------
_ANSI = re.compile(r"\x1b\[[0-9;]*m")
_GENERIC_PCT = re.compile(r"\[download\]\s+([\d.]+)%")


def parse_progress(line: str) -> dict | None:
    line = _ANSI.sub("", line).strip()
    if line.startswith(PROGRESS_PREFIX):
        parts = line[len(PROGRESS_PREFIX):].split("|", 3)
        try:
            pct = float(parts[0].strip().rstrip("%"))
        except ValueError:
            pct = None
        return {"percent": pct, "speed": parts[1].strip() if len(parts) > 1 else "",
                "eta": parts[2].strip() if len(parts) > 2 else "",
                "title": parts[3].strip() if len(parts) > 3 else ""}
    m = _GENERIC_PCT.search(line)
    if m:
        return {"percent": float(m.group(1)), "speed": "", "eta": "", "title": ""}
    return None


# Errors that signing in (browser cookies) may fix.
_AUTH_PATTERNS = [
    r"sign in to confirm", r"confirm you.?re not a bot", r"login required", r"use --cookies",
    r"cookies-from-browser", r"HTTP Error 403", r"HTTP Error 429", r"too many requests",
    r"members[- ]only", r"join this channel", r"age[- ]restricted", r"confirm your age",
    r"inappropriate for some users", r"private video", r"requires authentication",
    r"rate[- ]limit",
]
# Failures reading a browser's cookies — try the next browser.
_COOKIE_FAIL_PATTERNS = [
    r"could not copy .*cookie database", r"failed to decrypt", r"could not find .* cookies database",
    r"cookie.*database is locked", r"unsupported browser", r"failed to load cookies",
    r"could not find firefox", r"could not find .* profile", r"permission denied.*cookies",
    r"dpapi", r"app.?bound",
]
_AUTH_RE = re.compile("|".join(_AUTH_PATTERNS), re.IGNORECASE)
_COOKIE_FAIL_RE = re.compile("|".join(_COOKIE_FAIL_PATTERNS), re.IGNORECASE)
_RATE_RE = re.compile(r"HTTP Error 429|too many requests", re.IGNORECASE)


def classify_errors(text: str) -> str | None:
    """'cookie_fail' | 'auth' | None from yt-dlp output. Only ERROR lines count: YouTube warnings
    often suggest cookies when nothing is actually wrong."""
    joined = "\n".join(l for l in text.splitlines() if "ERROR" in l)
    if _COOKIE_FAIL_RE.search(joined):
        return "cookie_fail"
    if _AUTH_RE.search(joined):
        return "auth"
    return None


# The video itself is gone or private: an error of the site, not of the download. Region locks and
# "not available, try again later" are left out on purpose — those may pass.
_PRIVATE_RE = re.compile(r"private video|video is private", re.IGNORECASE)
_GONE_RE = re.compile(r"video has been removed|removed by the uploader|video is no longer available|"
                      r"account .*has been terminated|account .*has been closed|"
                      r"video unavailable\.?\s*(this video is unavailable\.?)?$", re.IGNORECASE)
_VIDEO_ERROR_RE = re.compile(r"ERROR: \[(?!youtube:)[^\]]+\] ([^\s:]+): (.+)")


def split_unavailable(text: str) -> tuple[dict[str, bool], str]:
    """({id: private?} of videos that are private or removed, the other ERROR lines)."""
    gone: dict[str, bool] = {}
    rest = []
    for line in text.splitlines():
        if "ERROR" not in line:
            continue
        m = _VIDEO_ERROR_RE.search(line)
        msg = m.group(2).strip() if m else ""
        if m and _PRIVATE_RE.search(msg):
            gone[m.group(1)] = True
        elif m and _GONE_RE.search(msg):
            gone[m.group(1)] = False
        else:
            rest.append(line)
    return gone, "\n".join(rest)


def is_rate_limited(text: str) -> bool:
    return bool(_RATE_RE.search(text))


# ---------- browsers ----------
def _browser_dirs() -> dict[str, list[Path]]:
    home = Path.home()
    if IS_WINDOWS:
        ad = Path(os.environ.get("APPDATA", home / "AppData/Roaming"))
        la = Path(os.environ.get("LOCALAPPDATA", home / "AppData/Local"))
        return {
            "firefox": [ad / "Mozilla/Firefox/Profiles"],
            "chrome": [la / "Google/Chrome/User Data"],
            "chromium": [la / "Chromium/User Data"],
            "edge": [la / "Microsoft/Edge/User Data"],
            "brave": [la / "BraveSoftware/Brave-Browser/User Data"],
            "vivaldi": [la / "Vivaldi/User Data"],
            "opera": [ad / "Opera Software/Opera Stable"],
        }
    cfg = Path(os.environ.get("XDG_CONFIG_HOME") or home / ".config")
    return {
        "firefox": [home / ".mozilla/firefox", cfg / "mozilla/firefox",
                    home / "snap/firefox/common/.mozilla/firefox",
                    home / ".var/app/org.mozilla.firefox/.mozilla/firefox"],
        "chrome": [cfg / "google-chrome"],
        "chromium": [cfg / "chromium", home / "snap/chromium/common/chromium"],
        "edge": [cfg / "microsoft-edge"],
        "brave": [cfg / "BraveSoftware/Brave-Browser"],
        "vivaldi": [cfg / "vivaldi"],
        "opera": [cfg / "opera"],
    }


def detect_browsers(order: list[str]) -> list[str]:
    """Installed browsers (a profile folder exists) in the given order."""
    dirs = _browser_dirs()
    found = [b for b in order if any(p.is_dir() for p in dirs.get(b, []))]
    # Browsers missing from the user's order go last.
    found += [b for b, ps in dirs.items() if b not in found and b not in order and any(p.is_dir() for p in ps)]
    return found
