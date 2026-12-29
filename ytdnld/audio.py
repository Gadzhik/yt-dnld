"""Audio from files that are already on disk: which videos to convert, where to, and the ffmpeg command.

The video files are never changed. If the audio track already has the wanted codec it is copied as is,
without re-encoding.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from .catalog import DOWNLOADED, Catalog, Entry
from .config import IS_WINDOWS
from .project import DATA_DIR, Project, source_kind
from .ytdlp import find_tool

FORMATS = ("m4a", "mp3", "opus")
MEDIA_EXT = {".mp4", ".mkv", ".webm", ".mov", ".avi", ".flv", ".m4v", ".ts",
             ".m4a", ".mp3", ".opus", ".ogg", ".aac", ".flac", ".wav"}
CODEC = {"m4a": "aac", "mp3": "mp3", "opus": "opus"}  # codec that can be copied into the format
ENCODE = {"m4a": ["-c:a", "aac", "-b:a", "160k"],
          "mp3": ["-c:a", "libmp3lame", "-q:a", "0"],
          "opus": ["-c:a", "libopus", "-b:a", "128k"]}
ID_RE = re.compile(r"\[([\w-]{6,})\]$")
TAB_RE = re.compile(r" - (Videos|Shorts|Live|Streams)$")


@dataclass
class Item:
    entry: Entry
    src: Path
    dst: Path


@dataclass
class Info:
    """What ffprobe says about a file."""
    codec: str = ""
    duration: float = 0.0
    cover: int | None = None  # index of the embedded picture stream
    tags: dict[str, str] = field(default_factory=dict)


def tools_available() -> bool:
    return bool(find_tool("ffmpeg") and find_tool("ffprobe"))


def output_path(project: Project, src: Path, fmt: str) -> Path:
    """<project>/<audio folder>/<same sub-folders and name as the video>.<fmt>"""
    base = project.path / project.audio_dir if project.audio_dir else project.path
    roots = [project.path / d for d in (project.audio_dir, project.video_dir) if d] + [project.path]
    rel = Path(src.name)
    for root in roots:
        try:
            rel = src.relative_to(root)
            break
        except ValueError:
            continue
    return base / rel.with_suffix("." + fmt)


def _files_by_id(project: Project) -> dict[str, Path]:
    """Videos on disk by the [id] in their names (moved folders, old imports). Audio is only a fallback."""
    skip = {DATA_DIR}
    out: dict[str, Path] = {}
    for root, dirs, files in os.walk(project.path):
        dirs[:] = [d for d in dirs if d not in skip]
        for name in files:
            f = Path(root) / name
            m = ID_RE.search(f.stem)
            if not m or f.suffix.lower() not in MEDIA_EXT:
                continue
            old = out.get(m.group(1))
            if old is None or (_is_audio(old) and not _is_audio(f)):
                out[m.group(1)] = f
    return out


def _is_audio(f: Path) -> bool:
    return f.suffix.lower() in {".m4a", ".mp3", ".opus", ".ogg", ".aac", ".flac", ".wav"}


def plan(project: Project, cat: Catalog, fmt: str, ids: list[str] | None = None) -> tuple[list[Item], int, int]:
    """(files to convert, how many already have this audio, how many downloaded videos have no file on disk)."""
    todo: list[Item] = []
    have = missing = 0
    index: dict[str, Path] | None = None
    entries = [cat.entries[i] for i in ids if i in cat.entries] if ids is not None else list(cat.entries.values())
    for e in entries:
        if e.status != DOWNLOADED:
            continue
        src = Path(e.file) if e.file else None
        if src is None or not src.is_file():
            if index is None:
                index = _files_by_id(project)
            src = index.get(e.id)
        if src is None:
            missing += 1
            continue
        dst = output_path(project, src, fmt)
        if src.suffix.lower() == "." + fmt or dst.is_file():
            have += 1
            continue
        todo.append(Item(e, src, dst))
    return todo, have, missing


def probe(path: Path) -> Info:
    kw = {"creationflags": subprocess.CREATE_NO_WINDOW} if IS_WINDOWS else {}
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
                           capture_output=True, timeout=30, **kw)
        return parse_probe(json.loads(r.stdout.decode("utf-8", "replace") or "{}"))
    except (OSError, ValueError, subprocess.SubprocessError):
        return Info()


def parse_probe(data: dict) -> Info:
    info = Info()
    fmt = data.get("format", {})
    try:
        info.duration = float(fmt.get("duration") or 0)
    except ValueError:
        pass
    info.tags = {k.lower(): v for k, v in fmt.get("tags", {}).items()}
    for s in data.get("streams", []):
        if s.get("codec_type") == "audio" and not info.codec:
            info.codec = s.get("codec_name", "")
            for k, v in s.get("tags", {}).items():  # Ogg/Opus keeps the tags in the stream
                info.tags.setdefault(k.lower(), v)
        elif s.get("codec_type") == "video" and s.get("disposition", {}).get("attached_pic") and info.cover is None:
            info.cover = s.get("index")
    return info


def tags_for(e: Entry, info: Info, src: Path, project: Project) -> dict[str, str]:
    """Player tags: channel = artist, playlist = album, position in the playlist = track number."""
    playlist = source_kind(e.source) == "playlist" if e.source else False
    album = TAB_RE.sub("", e.playlist)
    if not album and src.parent not in (project.path, project.video_dir_for(None), project.audio_dir_for(None)):
        album = src.parent.name
    artist = info.tags.get("artist") or ("" if playlist else album)
    tags = {"title": e.title, "artist": artist, "album": album,
            "track": e.index if playlist and e.index.isdigit() else ""}
    return {k: v for k, v in tags.items() if v}


def convert_args(src: Path, tmp: Path, fmt: str, info: Info, tags: dict[str, str]) -> list[str]:
    a = ["-hide_banner", "-v", "error", "-nostdin", "-nostats", "-progress", "pipe:1", "-y", "-i", str(src),
         "-map", "0:a:0"]
    if info.cover is not None and fmt != "opus":  # ffmpeg cannot write covers into Opus files
        a += ["-map", f"0:{info.cover}", "-c:v", "copy", "-disposition:v:0", "attached_pic"]
    a += ["-c:a", "copy"] if info.codec == CODEC[fmt] else ENCODE[fmt]
    if fmt == "mp3":
        a += ["-id3v2_version", "3"]  # understood by Windows and car players
    for k, v in tags.items():
        a += ["-metadata", f"{k}={v}"]
    return [*a, str(tmp)]
