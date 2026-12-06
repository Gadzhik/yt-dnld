"""Render the screenshots in docs/screenshots from made-up demo projects (no real data).

    python tools/make_screenshots.py

Runs Qt offscreen. Demo projects are created in a temporary folder that is shown as D:\\Videos.
"""
import os
import random
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if sys.platform == "win32":
    os.environ.setdefault("QT_QPA_FONTDIR", r"C:\Windows\Fonts")

from PySide6.QtGui import QFont  # noqa: E402
from PySide6.QtWidgets import (QApplication, QLabel, QLineEdit, QPlainTextEdit, QTableWidget,  # noqa: E402
                               QTreeWidget, QWidget)

OUT = ROOT / "docs" / "screenshots"
SHOWN_ROOT = r"D:\Videos"

TITLES = ["Installing Arch step by step", "Bash scripting in 20 minutes", "SSH keys explained",
          "Systemd timers instead of cron", "Hardening a home server", "Btrfs snapshots", "Hyprland from scratch",
          "Docker networking basics", "Git rebase without fear", "Neovim as an IDE", "Wayland vs X11",
          "Backups with restic", "Firewall with nftables", "Monitoring with Prometheus", "Ansible for beginners",
          "Tmux workflow", "Writing a CLI in Python", "Packaging for the AUR", "WireGuard VPN at home",
          "ZFS on Linux", "Containers without Docker", "Make your own dotfiles"]


def vid(i: int, seed: str) -> str:
    r = random.Random(f"{seed}{i}")
    return "".join(r.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_-") for _ in range(11))


def scrub(widget: QWidget, real: str) -> None:
    """Show the demo folder as SHOWN_ROOT everywhere in a window."""
    fix = lambda s: s.replace(real, SHOWN_ROOT).replace(real.replace("\\", "/"), SHOWN_ROOT)  # noqa: E731
    for w in [widget, *widget.findChildren(QWidget)]:
        if isinstance(w, QLineEdit):
            w.setText(fix(w.text()))
        elif isinstance(w, QLabel):
            w.setText(fix(w.text()))
        elif isinstance(w, QPlainTextEdit):
            w.setPlainText(fix(w.toPlainText()))
        elif isinstance(w, QTableWidget):
            for r in range(w.rowCount()):
                for c in range(w.columnCount()):
                    it = w.item(r, c)
                    if it:
                        it.setText(fix(it.text()))
        elif isinstance(w, QTreeWidget):
            stack = [w.topLevelItem(i) for i in range(w.topLevelItemCount())]
            while stack:
                it = stack.pop()
                for c in range(w.columnCount()):
                    it.setText(c, fix(it.text(c)))
                stack += [it.child(i) for i in range(it.childCount())]


def main() -> int:
    from ytdnld import i18n
    from ytdnld.catalog import DOWNLOADED, NEW, Catalog, Entry
    from ytdnld.config import Settings
    from ytdnld.jobs import DONE, RUNNING, CheckJob, DownloadJob
    from ytdnld.project import Project, Source

    i18n.set_language("en")
    app = QApplication([])
    app.setFont(QFont("Segoe UI" if sys.platform == "win32" else "Sans", 9))
    tmp = Path(tempfile.mkdtemp(prefix="ytdnld-demo-"))
    real = str(tmp)
    OUT.mkdir(parents=True, exist_ok=True)
    try:
        def project(name, sources, n_done, n_new, mode="builtin", script="", checked="2026-12-06 09:15"):
            folder = tmp / name
            folder.mkdir()
            p = Project(folder=str(folder), name=name, sources=[Source(u) for u in sources], mode=mode,
                        script_windows=script, last_check=checked)
            if script:
                (folder / script).write_text("# demo\n", encoding="utf-8")
            p.save()
            cat = Catalog.for_project(p)
            titles = random.Random(name).sample(TITLES, len(TITLES))
            for i in range(n_done + n_new):
                done = i >= n_new
                title = titles[i % len(titles)] + ("" if i < len(TITLES) else f" (part {i // len(TITLES) + 1})")
                d = f"2026{12 - i // 9:02d}{28 - (i * 3) % 27:02d}"
                e = Entry(vid(i, name), title, d, name, DOWNLOADED if done else NEW,
                          str(folder / name / f"{d[:4]}-{d[4:6]}-{d[6:]} - {title} [{vid(i, name)}].mp4") if done else "",
                          "2026-12-06 09:15", sources[0] if sources else "")
                cat.entries[e.id] = e
            cat.save()
            return p

        linux = project("Linux Tips", ["https://www.youtube.com/@linuxtips-demo/videos"], 46, 3)
        py = project("Python Course", ["https://www.youtube.com/playlist?list=PLdemo0000000000000000000000001",
                                       "https://www.youtube.com/playlist?list=PLdemo0000000000000000000000002",
                                       "https://www.youtube.com/playlist?list=PLdemo0000000000000000000000003"], 64, 2)
        draw = project("Drawing School", ["https://boosty.to/drawing-demo?postsTagsIds=101,202"], 31, 1)
        space = project("Space Lectures", ["https://vimeo.com/channels/space-demo"], 12, 0)
        old = project("Retro Games", [], 88, 0, mode="script", script="update.ps1", checked="")

        s = Settings()
        s._path = tmp / "settings.json"
        s.projects = [p.folder for p in (linux, py, draw, space, old)]

        from ytdnld.ui.catalog_dialog import CatalogDialog
        from ytdnld.ui.check_dialog import CheckDialog
        from ytdnld.ui.main_window import MainWindow
        from ytdnld.ui.project_dialog import ProjectDialog
        from ytdnld.ui.settings_dialog import SettingsDialog

        def shot(w: QWidget, name: str, size=None) -> None:
            if size:
                w.resize(*size)
            w.show()
            app.processEvents()
            if not size:
                w.adjustSize()
                app.processEvents()
            scrub(w, real)
            app.processEvents()
            w.grab().save(str(OUT / name))
            print("saved", OUT / name)

        # ---- main window with a few jobs ----
        w = MainWindow(s)
        w.status_text[linux.folder] = "new: 3"
        w.status_text[py.folder] = "downloading…"
        w.status_text[space.folder] = "new: 0"
        job = DownloadJob(s, py, py.sources[1], None)
        job.state, job.percent = RUNNING, 47.3
        job.detail = "3.2MiB/s · ETA 01:12 · 014 - Decorators and closures"
        job.log = ["▶ Download: https://www.youtube.com/playlist?list=PLdemo0000000000000000000000002",
                   "   Command: yt-dlp --encoding utf-8 --newline ... --download-archive archive.txt "
                   "https://www.youtube.com/playlist?list=PLdemo0000000000000000000000002",
                   "[youtube:tab] Extracting URL: https://www.youtube.com/playlist?list=PLdemo0000000000000000000000002",
                   "[youtube:tab] Downloading 2 items of 33",
                   "[download] Destination: Python Course - Advanced/014 - Decorators and closures [x1Demo_4Ab].mp4",
                   "[dl] 47.3%|3.2MiB/s|01:12|Decorators and closures"]
        chk = CheckJob(s, linux)
        chk.state, chk.percent, chk.detail = DONE, 100.0, "new videos: 3"
        chk.log = ["▶ Check: https://www.youtube.com/@linuxtips-demo/videos", "New videos: 3"]
        for j in (chk, job):
            w.queue.jobs.append(j)
            w._job_added(j)
        w.refresh_projects()
        w.jtable.selectRow(1)
        w.tools_label.setText("yt-dlp: 2026.12.06 · ffmpeg: found")
        shot(w, "main-window.png", (1250, 720))

        # ---- check results ----
        checks = []
        for p, n in ((linux, 3), (py, 2), (draw, 1), (space, 0)):
            c = CheckJob(s, p)
            cat = Catalog.for_project(p)
            news = [e for e in cat.entries.values() if e.status == NEW][:n]
            for k, e in enumerate(news):
                url = p.sources[k % len(p.sources)].url
                c.new.setdefault(url, []).append({"id": e.id, "title": e.title, "upload_date": e.upload_date})
            checks.append(c)
        shot(CheckDialog(checks, [old]), "check-results.png", (900, 520))

        # ---- dialogs ----
        d = ProjectDialog(s, new=True)
        d.urls.setPlainText("https://www.youtube.com/@linuxtips-demo\nhttps://boosty.to/drawing-demo?postsTagsIds=101,202")
        shot(d, "new-project.png")
        shot(CatalogDialog(linux), "video-log.png", (1000, 520))
        shot(SettingsDialog(s, tab=1), "settings.png")
        job.state = DONE  # demo job: nothing to stop
        w.close()
    finally:
        app.processEvents()
        shutil.rmtree(tmp, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
