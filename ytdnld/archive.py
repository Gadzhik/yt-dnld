"""yt-dlp --download-archive files: lines like "youtube <id>"."""
from __future__ import annotations

import re
from pathlib import Path

LINE_RE = re.compile(r"^[a-z0-9_]+ [\w-]+$", re.IGNORECASE)


def read_ids(path: Path) -> set[str]:
    """Video IDs from an archive (without the extractor prefix)."""
    ids: set[str] = set()
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if LINE_RE.match(line):
                    ids.add(line.split(" ", 1)[1])
    except FileNotFoundError:
        pass
    return ids


def read_all(paths: list[Path]) -> set[str]:
    out: set[str] = set()
    for p in paths:
        out |= read_ids(p)
    return out


def is_archive_file(path: Path, max_bytes: int = 5_000_000) -> bool:
    """Does the file look like a download archive: every non-empty line is "extractor id"."""
    try:
        if path.stat().st_size == 0 or path.stat().st_size > max_bytes:
            return False
        lines = [l.strip() for l in path.read_text(encoding="utf-8", errors="replace").splitlines() if l.strip()]
    except OSError:
        return False
    return bool(lines) and all(LINE_RE.match(l) for l in lines)


def extractor_of(path: Path) -> str:
    """Extractor of the first line (youtube, boosty, ...)."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                if LINE_RE.match(line.strip()):
                    return line.split(" ", 1)[0].lower()
    except OSError:
        pass
    return ""
