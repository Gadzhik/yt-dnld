"""Per-project video log: <folder>/.yt-dnld/videos.csv — titles, dates, statuses and files."""
from __future__ import annotations

import csv
import datetime as dt
import os
from dataclasses import asdict, dataclass, fields
from pathlib import Path

FILE_NAME = "videos.csv"

NEW = "new"
DOWNLOADED = "downloaded"
SKIPPED = "skipped"
FAILED = "failed"
UNAVAILABLE = "unavailable"  # private or removed from the site
IGNORED = (SKIPPED, UNAVAILABLE)  # not new and not downloaded until the user says so

def status_label(status: str) -> str:
    from .i18n import tr
    return {NEW: tr("new"), DOWNLOADED: tr("downloaded"), SKIPPED: tr("skipped"), FAILED: tr("error"),
            UNAVAILABLE: tr("unavailable")}.get(status, status)


def now() -> str:
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M")


def _clean(v: str | None) -> str:
    v = (v or "").strip()
    return "" if v in ("NA", "None", "[Private video]", "[Deleted video]") else v


@dataclass
class Entry:
    id: str
    title: str = ""
    upload_date: str = ""
    playlist: str = ""
    status: str = NEW
    file: str = ""
    found_at: str = ""
    source: str = ""
    index: str = ""  # position in the playlist/channel at the last check
    url: str = ""  # link to the video/post (for non-YouTube hosts)
    audio: str = ""  # audio file made from the video, or downloaded instead of it


class Catalog:
    def __init__(self, path: Path):
        self.path = path
        self.entries: dict[str, Entry] = {}
        self.load()

    @classmethod
    def for_project(cls, project) -> "Catalog":
        return cls(project.data_dir / FILE_NAME)

    def load(self) -> None:
        self.entries.clear()
        if not self.path.exists():
            return
        names = {f.name for f in fields(Entry)}
        with open(self.path, encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                if row.get("id"):
                    e = Entry(**{k: (v or "") for k, v in row.items() if k in names})
                    self.entries[e.id] = e

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        with open(tmp, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=[x.name for x in fields(Entry)])
            w.writeheader()
            for e in self.entries.values():
                w.writerow(asdict(e))
        os.replace(tmp, self.path)

    # ---------- updates ----------
    def _get(self, vid: str) -> Entry:
        e = self.entries.get(vid)
        if e is None:
            e = Entry(id=vid, found_at=now())
            self.entries[vid] = e
        return e

    def set_info(self, vid: str, title: str = "", upload_date: str = "", playlist: str = "",
                 source: str = "", index: str = "", url: str = "") -> Entry:
        """Update fields without overwriting known values with empty ones."""
        e = self._get(vid)
        for attr, val in (("title", title), ("upload_date", upload_date), ("playlist", playlist),
                          ("source", source), ("index", index), ("url", url)):
            val = _clean(val)
            if val:
                setattr(e, attr, val)
        return e

    def apply_listing(self, items: list[dict], downloaded_ids: set[str], source: str = "") -> list[Entry]:
        """A check result: store titles of all videos, return the new (not downloaded) ones."""
        new: list[Entry] = []
        for it in items:
            old = self.entries.get(it["id"])
            if old and old.status == UNAVAILABLE and not old.title and _clean(it.get("title")):
                old.status = NEW  # it was private and has been published since
            e = self.set_info(it["id"], it.get("title", ""), it.get("upload_date", ""),
                              it.get("playlist", ""), source, it.get("index", ""), it.get("url", ""))
            if it["id"] in downloaded_ids:
                e.status = DOWNLOADED
            elif e.status not in IGNORED:
                e.status = NEW
                new.append(e)
        return new

    def mark_downloaded(self, vid: str, title: str = "", upload_date: str = "", file: str = "") -> None:
        e = self.set_info(vid, title, upload_date)
        e.status = DOWNLOADED
        if _clean(file):
            e.file = file.strip()

    def sync_with_archive(self, downloaded_ids: set[str]) -> int:
        """Mark everything in the archive as downloaded. Returns the number of changes."""
        changed = 0
        for vid in downloaded_ids:
            e = self.entries.get(vid)
            if e is None:
                self.entries[vid] = Entry(id=vid, status=DOWNLOADED, found_at=now())
                changed += 1
            elif e.status != DOWNLOADED:
                e.status = DOWNLOADED
                changed += 1
        return changed

    def import_done_file(self, path: Path, audio: bool = False) -> list[str]:
        """Lines written by --print-to-file after_move: id<TAB>title<TAB>upload_date<TAB>filepath.
        Returns the IDs. audio = the files are audio."""
        ids: list[str] = []
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                for line in f:
                    parts = line.rstrip("\r\n").split("\t")
                    if len(parts) >= 4 and parts[0]:
                        self.mark_downloaded(parts[0], parts[1], parts[2], parts[3])
                        if audio:
                            self.entries[parts[0]].audio = parts[3].strip()
                        ids.append(parts[0])
        except FileNotFoundError:
            pass
        return ids

    # ---------- queries ----------
    def new_entries(self) -> list[Entry]:
        return [e for e in self.entries.values() if e.status == NEW]

    def count(self, status: str) -> int:
        return sum(1 for e in self.entries.values() if e.status == status)
