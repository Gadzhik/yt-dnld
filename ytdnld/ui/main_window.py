"""Main window: projects, jobs, log."""
from __future__ import annotations

import shutil
import subprocess
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QByteArray, QProcess, Qt, QTimer
from PySide6.QtGui import QAction, QCloseEvent, QKeySequence
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QHBoxLayout, QHeaderView, QLabel, QMainWindow, QMenu,
                               QMessageBox, QPlainTextEdit, QProgressBar, QPushButton, QSplitter, QSystemTrayIcon,
                               QTableWidget, QTableWidgetItem, QToolBar, QVBoxLayout, QWidget)

from .. import __version__
from .. import audio as au
from .. import notify, ytdlp
from ..catalog import DOWNLOADED, NEW, Catalog
from ..config import IS_WINDOWS, Settings
from ..i18n import tr
from ..importer import fill_catalog, scan
from ..jobs import (DONE, FAILED, PENDING, RUNNING, CheckJob, CommandJob, ConvertJob, DownloadJob, Job, JobQueue, ScriptJob,
                    UpdateYtdlpJob, state_label)
from ..platform_info import distro, install_command, system_update_command
from ..project import Project
from ..schedule import format_time, in_window, is_due, next_check
from .catalog_dialog import CatalogDialog
from .check_dialog import CheckDialog
from .common import RESOURCES, app_icon, ask_audio_format, open_path
from .import_dialog import ImportDialog
from .project_dialog import ProjectDialog
from .settings_dialog import SettingsDialog

DOCS = Path(__file__).resolve().parents[2] / "docs" / "USER_GUIDE.md"


def mode_label(mode: str) -> str:
    return {"builtin": tr("yt-dnld"), "script": tr("script")}.get(mode, mode)


class MainWindow(QMainWindow):
    def __init__(self, settings: Settings):
        super().__init__()
        self.settings = settings
        self.queue = JobQueue(settings)
        self.projects: list[Project] = []
        self.status_text: dict[str, str] = {}
        self.check_session: list[CheckJob] | None = None
        self.check_unchecked: list[Project] = []
        self.job_rows: dict[str, int] = {}
        self.current_log_job: Job | None = None
        # automatic checks
        self.check_auto = False  # the running check session was started by the timer
        self.auto_results: list[CheckJob] = []  # last automatic check with new videos
        self.auto_results_open = False  # results not yet shown to / handled by the user
        self.pending_auto_download = False  # waiting for the download window
        self.auto_jobs: list[Job] = []
        self._quitting = False
        self._tray_hint_shown = False

        self.setWindowTitle(tr("yt-dnld {v} — download and update channels and playlists", v=__version__))
        self.setWindowIcon(app_icon())
        self.resize(1250, 800)
        self._build_ui()
        self._build_tray()
        self.queue.added.connect(self._job_added)
        self.queue.changed.connect(self._job_changed)
        self.queue.job_finished.connect(self._job_finished)
        self.load_projects()
        QTimer.singleShot(200, self._show_tool_versions)
        self.auto_timer = QTimer(self)
        self.auto_timer.setInterval(60_000)
        self.auto_timer.timeout.connect(self._tick)
        self.auto_timer.start()
        QTimer.singleShot(30_000, self._tick)  # first automatic check shortly after start
        self._update_tray_tooltip()

    # ================================================================ UI
    def _build_ui(self) -> None:
        tb = QToolBar(tr("Main"))
        tb.setMovable(False)
        tb.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        self.addToolBar(tb)

        def act(text, slot, shortcut=None, tip=""):
            a = QAction(text, self)
            a.triggered.connect(slot)
            if shortcut:
                a.setShortcut(QKeySequence(shortcut))
            a.setToolTip(tip or text)
            tb.addAction(a)
            return a

        act("➕ " + tr("New project"), self.add_project, "Ctrl+N", tr("Download a channel or playlists by URL"))
        act("📂 " + tr("Import downloaded"), self.import_projects, "Ctrl+I", tr("Add folders you already downloaded"))
        tb.addSeparator()
        a = act("🔄 " + tr("Check for new videos"), self.check_all, "F5", tr("Check every project for new videos"))
        f = a.font()
        f.setBold(True)
        a.setFont(f)
        act("⬇ " + tr("Download new everywhere"), self.download_all, None,
            tr("Download everything new in every project, without checking first"))
        tb.addSeparator()
        act("⚙ " + tr("Settings"), self.open_settings)
        act("⟳ " + tr("Update yt-dlp"), self.update_ytdlp)
        act("❔ " + tr("Help"), self.open_help, "F1")

        split = QSplitter(Qt.Orientation.Vertical)
        self.setCentralWidget(split)

        # ---- projects ----
        cols = [tr("Project"), tr("Downloads by"), tr("Host / sources"), tr("Downloaded"), tr("New"),
                tr("Last check"), tr("Status"), tr("Folder")]
        self.ptable = QTableWidget(0, len(cols))
        self.ptable.setHorizontalHeaderLabels(cols)
        self.ptable.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.ptable.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.ptable.horizontalHeader().setSectionResizeMode(7, QHeaderView.ResizeMode.Stretch)
        self.ptable.verticalHeader().setVisible(False)
        self.ptable.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.ptable.customContextMenuRequested.connect(self._project_menu)
        self.ptable.cellDoubleClicked.connect(lambda r, _c: self.show_catalog(self.projects[r]))
        pw = QWidget()
        pl = QVBoxLayout(pw)
        pl.setContentsMargins(4, 4, 4, 0)
        row = QHBoxLayout()
        row.addWidget(QLabel(tr("<b>Projects</b> (double-click — video log, right-click — actions)")))
        row.addStretch()
        for text, slot in ((tr("Check"), self.check_selected), (tr("Download new"), self.download_selected),
                           (tr("Video log"), lambda: self._for_selected(self.show_catalog)),
                           (tr("Edit"), lambda: self._for_selected(self.edit_project)),
                           (tr("Open folder"), lambda: self._for_selected(lambda p: open_path(p.folder)))):
            b = QPushButton(text)
            b.clicked.connect(slot)
            row.addWidget(b)
        pl.addLayout(row)
        pl.addWidget(self.ptable)
        split.addWidget(pw)

        # ---- jobs ----
        jw = QWidget()
        jl = QVBoxLayout(jw)
        jl.setContentsMargins(4, 0, 4, 0)
        row = QHBoxLayout()
        row.addWidget(QLabel(tr("<b>Jobs</b>")))
        row.addStretch()
        for text, slot in ((tr("Stop"), self.stop_selected_job), (tr("Stop all"), self.queue.cancel_all),
                           (tr("Clear finished"), self.clear_finished)):
            b = QPushButton(text)
            b.clicked.connect(slot)
            row.addWidget(b)
        jl.addLayout(row)
        jcols = [tr("Project"), tr("Job"), tr("Progress"), tr("Status"), tr("Details")]
        self.jtable = QTableWidget(0, len(jcols))
        self.jtable.setHorizontalHeaderLabels(jcols)
        self.jtable.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.jtable.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.jtable.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.jtable.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        self.jtable.verticalHeader().setVisible(False)
        self.jtable.setColumnWidth(1, 300)
        self.jtable.setColumnWidth(2, 160)
        self.jtable.itemSelectionChanged.connect(self._job_selected)
        jl.addWidget(self.jtable)
        split.addWidget(jw)

        # ---- log ----
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(5000)
        self.log.setPlaceholderText(tr("Select a job to see its output."))
        f = self.log.font()
        f.setFamily("Consolas" if IS_WINDOWS else "monospace")
        self.log.setFont(f)
        split.addWidget(self.log)
        split.setSizes([360, 220, 220])

        self.auto_label = QLabel()
        self.statusBar().addPermanentWidget(self.auto_label)
        self.tools_label = QLabel()
        self.statusBar().addPermanentWidget(self.tools_label)

    # ================================================================ tray
    def _build_tray(self) -> None:
        self.tray: QSystemTrayIcon | None = None
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        self.tray = QSystemTrayIcon(app_icon(), self)
        m = QMenu(self)
        m.addAction(tr("Show yt-dnld"), self.show_window)
        m.addAction(tr("Check for new videos"), self.check_all)
        m.addAction(tr("Download new everywhere"), self.download_all)
        m.addSeparator()
        self.pause_action = m.addAction(tr("Pause automatic checks"))
        self.pause_action.setCheckable(True)
        self.pause_action.setChecked(self.settings.auto_paused)
        self.pause_action.toggled.connect(self._set_paused)
        m.addAction(tr("Settings…"), lambda: self.open_settings(tab=1))
        m.addSeparator()
        m.addAction(tr("Quit"), self.quit_app)
        self.tray.setContextMenu(m)
        self.tray.activated.connect(self._tray_activated)
        self.tray.messageClicked.connect(self._message_clicked)
        self.tray.show()

    def _tray_activated(self, reason) -> None:
        if reason in (QSystemTrayIcon.ActivationReason.Trigger, QSystemTrayIcon.ActivationReason.DoubleClick):
            if self.isVisible() and not self.isMinimized() and reason == QSystemTrayIcon.ActivationReason.Trigger:
                self.hide()
            else:
                self.show_window()

    def show_window(self) -> None:
        self.showNormal()
        self.raise_()
        self.activateWindow()
        if self.auto_results_open and not self.pending_auto_download and self.check_session is None:
            self._open_auto_results()

    def _message_clicked(self) -> None:
        self.show_window()

    def _open_auto_results(self) -> None:
        self.auto_results_open = False
        checks = [c for c in self.auto_results if c.new_count]
        if checks:
            self.check_unchecked = []
            self._show_check_results(checks)

    def _set_paused(self, paused: bool) -> None:
        self.settings.auto_paused = paused
        self.settings.save()
        self._update_tray_tooltip()

    def quit_app(self) -> None:
        self._quitting = True
        if not self.close():
            self._quitting = False

    def notify_desktop(self, title: str, text: str, force: bool = False) -> None:
        if not (force or self.settings.notify_desktop):
            return
        if self.tray:
            self.tray.showMessage(title, text, app_icon(), 15000)
        elif not IS_WINDOWS and shutil.which("notify-send"):
            QProcess.startDetached("notify-send", ["-a", "yt-dnld", "-i", str(RESOURCES / "icon.png"), title, text])

    def notify(self, title: str, text: str) -> None:
        self.notify_desktop(title, text)
        notify.send_remote_async(self.settings, title, text)

    def _update_tray_tooltip(self) -> None:
        s = self.settings
        if not s.auto_check_hours:
            state = tr("automatic checks are off")
        elif s.auto_paused:
            state = tr("automatic checks are paused")
        else:
            nxt = next_check(s.last_auto_check, s.auto_check_hours, datetime.now())
            state = tr("next check: {t}", t=nxt.strftime("%H:%M") if nxt else "—")
        if self.pending_auto_download:
            state += " · " + tr("downloads wait for {w}", w=s.download_window)
        elif s.auto_check_hours and s.auto_download != "off":
            state += " · " + tr("new videos download automatically")
        self.auto_label.setText(state)
        if self.tray:
            self.tray.setToolTip(f"yt-dnld — {state}")

    # ================================================================ automatic checks
    def _tick(self) -> None:
        s = self.settings
        now = datetime.now()
        if self.pending_auto_download and s.auto_download != "window":
            self.pending_auto_download = False  # switched off while waiting: let the user choose instead
            self.auto_results_open = True
        if self.pending_auto_download and not s.auto_paused and in_window(s.download_window, now):
            self.pending_auto_download = False
            self._auto_download(self.auto_results)
        if (s.auto_check_hours and not s.auto_paused and self.check_session is None
                and is_due(s.last_auto_check, s.auto_check_hours, now)):
            s.last_auto_check = format_time(now)
            s.save()
            self._start_check([p for p in self.projects if Path(p.folder).exists()], auto=True)
        self._update_tray_tooltip()

    def _auto_check_done(self, checks: list[CheckJob]) -> None:
        s = self.settings
        found = [c for c in checks if c.new_count]
        self.auto_results = found
        total = sum(c.new_count for c in found)
        if not total:
            self._update_tray_tooltip()
            return
        text = ", ".join(f"{c.project.name}: {c.new_count}" for c in found)
        mode = s.auto_download
        if mode == "always" or (mode == "window" and in_window(s.download_window, datetime.now())):
            self._auto_download(found)
            title = tr("New videos: {n} — downloading", n=total)
        elif mode == "window":
            self.pending_auto_download = True
            title = tr("New videos: {n} — downloading at {w}", n=total, w=s.download_window)
        else:
            self.auto_results_open = True
            title = tr("New videos: {n}", n=total)
            text += "\n" + tr("Click to choose what to download.")
        self.notify(title, text)
        self._update_tray_tooltip()

    def _auto_download(self, checks: list[CheckJob]) -> None:
        self.auto_results_open = False
        for c in checks:
            p = c.project
            if p.mode == "script":
                job = ScriptJob(self.settings, p)
                if self.queue.submit(job):
                    self.auto_jobs.append(job)
            else:
                self.auto_jobs += self.download_project(p, {url: [] for url, v in c.new.items() if v})
        self._update_tray_tooltip()

    def _auto_jobs_finished(self) -> None:
        jobs, self.auto_jobs = self.auto_jobs, []
        n = sum(getattr(j, "downloaded", 0) for j in jobs)
        failed = sum(1 for j in jobs if j.state == FAILED)
        text = tr("Downloaded videos: {n}", n=n)
        if failed:
            text += " · " + tr("jobs with errors: {n}", n=failed)
        self.notify(tr("Automatic download finished"), text)

    # ================================================================ projects
    def load_projects(self) -> None:
        self.projects = []
        missing, rescanned = [], []
        for folder in self.settings.projects:
            try:
                p = Project.load(folder)
            except (OSError, ValueError, TypeError):
                missing.append(folder)
                continue
            if not p.sources:
                # An old import that found no URLs (scripts in a sub-folder, Boosty) — rescan it.
                try:
                    r = scan(folder, use_saved=False)
                    if r.project.sources:
                        p = r.project
                        p.save()
                        fill_catalog(p)
                        rescanned.append(p.name)
                except OSError:
                    pass
            self.projects.append(p)
        if missing:
            self.statusBar().showMessage(tr("Project folders not found: {list}", list="; ".join(missing)), 15000)
        elif rescanned:
            self.statusBar().showMessage(tr("Rescanned projects (URLs found): {list}", list=", ".join(rescanned)),
                                         15000)
        self.refresh_projects()

    def _sources_label(self, p: Project) -> str:
        kinds = {"channel": tr("channel"), "playlist": tr("playlist"), "video": tr("video"), "boosty": tr("blog"),
                 "site": "", "other": "?"}
        groups: dict[str, list[str]] = {}
        for s in p.sources:
            groups.setdefault(s.host, []).append(kinds.get(s.kind, ""))
        return "; ".join(
            f"{h}: " + ", ".join(f"{k} ×{v.count(k)}" if v.count(k) > 1 else k for k in dict.fromkeys(v) if k)
            if any(v) else h for h, v in groups.items()) or "—"

    def refresh_projects(self) -> None:
        sel = self._selected_projects()
        self.ptable.setRowCount(len(self.projects))
        for r, p in enumerate(self.projects):
            exists = Path(p.folder).exists()
            try:
                cat = Catalog.for_project(p) if exists else None
            except OSError:
                cat = None
            vals = [p.name, mode_label(p.mode) + (f" ({p.script})" if p.mode == "script" else ""),
                    self._sources_label(p), str(cat.count(DOWNLOADED)) if cat else "?",
                    str(cat.count(NEW)) if cat else "?", p.last_check or "—",
                    self.status_text.get(p.folder, "" if exists else tr("folder not found")), p.folder]
            for c, v in enumerate(vals):
                it = QTableWidgetItem(v)
                if c == 4 and cat and cat.count(NEW):
                    f = it.font()
                    f.setBold(True)
                    it.setFont(f)
                    it.setForeground(Qt.GlobalColor.darkGreen)
                self.ptable.setItem(r, c, it)
        self.ptable.resizeColumnsToContents()
        self.ptable.horizontalHeader().setSectionResizeMode(7, QHeaderView.ResizeMode.Stretch)
        for r, p in enumerate(self.projects):
            if p in sel:
                self.ptable.selectRow(r)

    def _selected_projects(self) -> list[Project]:
        if not self.ptable.selectionModel():
            return []
        rows = sorted({i.row() for i in self.ptable.selectionModel().selectedRows()})
        return [self.projects[r] for r in rows if r < len(self.projects)]

    def _need_selection(self) -> list[Project]:
        ps = self._selected_projects()
        if not ps:
            QMessageBox.information(self, tr("Projects"), tr("Select a project in the list."))
        return ps

    def _for_selected(self, fn) -> None:
        for p in self._need_selection()[:5]:
            fn(p)

    def register(self, p: Project) -> None:
        self.settings.add_project(Path(p.folder))
        self.settings.save()
        same = [x for x in self.projects if Path(x.folder).resolve() == Path(p.folder).resolve()]
        if same:
            self.projects = [p if x is same[0] else x for x in self.projects]
        else:
            self.projects.append(p)

    def add_project(self) -> None:
        dlg = ProjectDialog(self.settings, new=True, parent=self)
        if not dlg.exec():
            return
        for p in dlg.result_projects:
            if Project.exists_in(p.folder):
                old = Project.load(p.folder)
                have = {s.url for s in old.sources}
                old.sources += [s for s in p.sources if s.url not in have]
                p = old
                QMessageBox.information(self, tr("Project"),
                                        tr("{folder} already has a project — the URLs were added to it.",
                                           folder=p.folder))
            Path(p.folder).mkdir(parents=True, exist_ok=True)
            p.save()
            self.register(p)
            if dlg.start_now.isChecked():
                self.download_project(p)
        self.refresh_projects()

    def edit_project(self, p: Project) -> None:
        before = (p.media, p.audio_format)
        dlg = ProjectDialog(self.settings, p, parent=self)
        if dlg.exec():
            p.save()
            self.refresh_projects()
            if p.mode == "builtin" and p.media != "video" and (p.media, p.audio_format) != before:
                self._offer_audio(p)

    def _offer_audio(self, p: Project) -> None:
        """The project was switched to audio: downloaded videos are not downloaded again, offer to convert them."""
        if not au.tools_available():
            return
        todo, _have, _missing = au.plan(p, Catalog.for_project(p), p.audio_format)
        if todo and QMessageBox.question(
                self, tr("Convert to audio"),
                tr("{n} videos of this project are already downloaded and will not be downloaded again.\n"
                   "Make {f} files from them? The videos stay as they are.", n=len(todo), f=p.audio_format)
                ) == QMessageBox.StandardButton.Yes:
            self.queue.submit(ConvertJob(self.settings, p, p.audio_format))

    def convert_project(self, p: Project) -> None:
        n = Catalog.for_project(p).count(DOWNLOADED)
        if not n:
            QMessageBox.information(self, tr("Convert to audio"), tr("This project has no downloaded videos yet."))
            return
        fmt = ask_audio_format(self, p, tr("Downloaded videos: {n}. Those that already have this audio are skipped.",
                                           n=n))
        if fmt:
            self.queue.submit(ConvertJob(self.settings, p, fmt))

    def rescan_project(self, p: Project) -> None:
        r = scan(p.folder, use_saved=False)
        dlg = ProjectDialog(self.settings, r.project, parent=self)
        dlg.setWindowTitle(tr("Rescanned: {name} — review and save", name=p.name))
        if not dlg.exec():
            return
        new = dlg.result_projects[0]
        new.save()
        fill_catalog(new)
        self.projects = [new if x is p else x for x in self.projects]
        self.refresh_projects()

    def remove_project(self, p: Project) -> None:
        if QMessageBox.question(self, tr("Remove project"),
                                tr("Remove “{name}” from yt-dnld?\nFiles and videos in the folder stay where they are.",
                                   name=p.name)) != QMessageBox.StandardButton.Yes:
            return
        self.settings.remove_project(Path(p.folder))
        self.settings.save()
        self.projects.remove(p)
        self.refresh_projects()

    def import_projects(self) -> None:
        dlg = ImportDialog(self.settings, {str(Path(p.folder)) for p in self.projects}, self)
        if not dlg.exec():
            return
        n = 0
        for p in dlg.selected():
            try:
                p.save()
                fill_catalog(p)
                self.register(p)
                n += 1
            except OSError as e:
                QMessageBox.warning(self, tr("Import"), f"{p.folder}: {e}")
        self.refresh_projects()
        if n:
            self.statusBar().showMessage(tr("Imported projects: {n}. Press “Check for new videos” to find new videos "
                                            "and store their titles.", n=n), 20000)

    def show_catalog(self, p: Project) -> None:
        CatalogDialog(p, self, self.queue).exec()
        self.refresh_projects()

    def _project_menu(self, pos) -> None:
        ps = self._selected_projects()
        if not ps:
            return
        p = ps[0]
        m = QMenu(self)
        m.addAction(tr("Check for new videos"), self.check_selected)
        m.addAction(tr("Download new"), self.download_selected)
        if p.mode == "builtin" and p.script:
            m.addAction(tr("Run the project script ({s})", s=p.script),
                        lambda: self.queue.submit(ScriptJob(self.settings, p)))
        m.addSeparator()
        m.addAction(tr("Video log…"), lambda: self.show_catalog(p))
        m.addAction(tr("Convert to audio…"), lambda: self.convert_project(p))
        m.addAction(tr("Open folder"), lambda: open_path(p.folder))
        m.addAction(tr("Edit…"), lambda: self.edit_project(p))
        m.addAction(tr("Rescan folder…"), lambda: self.rescan_project(p))
        m.addSeparator()
        m.addAction(tr("Remove from yt-dnld…"), lambda: self.remove_project(p))
        m.exec(self.ptable.viewport().mapToGlobal(pos))

    # ================================================================ actions
    def download_project(self, p: Project, plan: dict | None = None, audio: str = "") -> list[Job]:
        """plan: {url: [videos] | []} — [] means "everything new per the archive"; None = all sources.
        audio = download as audio in this format, whatever the project setting is.
        Returns the jobs that were queued."""
        jobs: list[Job] = []
        if p.mode == "script":
            job = ScriptJob(self.settings, p)
            return [job] if self.queue.submit(job) else []
        for src in p.active_sources:
            if src.kind == "other" or (plan is not None and src.url not in plan):
                continue
            only = plan.get(src.url) if plan else None
            job = DownloadJob(self.settings, p, src, only or None, audio)
            if self.queue.submit(job):
                jobs.append(job)
        return jobs

    def download_selected(self) -> None:
        for p in self._need_selection():
            self.download_project(p)

    def download_all(self) -> None:
        if QMessageBox.question(self, tr("Download new"),
                                tr("Download new videos in every project (projects with their own script run "
                                   "it)?")) != QMessageBox.StandardButton.Yes:
            return
        for p in self.projects:
            if Path(p.folder).exists():
                self.download_project(p)

    def check_all(self) -> None:
        self._start_check([p for p in self.projects if Path(p.folder).exists()])

    def check_selected(self) -> None:
        ps = self._need_selection()
        if ps:
            self._start_check(ps)

    def _start_check(self, projects: list[Project], auto: bool = False) -> None:
        if self.check_session is not None:
            if not auto:
                QMessageBox.information(self, tr("Check"), tr("A check is already running."))
            return
        if not projects:
            if not auto:
                QMessageBox.information(self, tr("Check"),
                                        tr("No projects yet. Add a new one or import downloaded folders."))
            return
        if ytdlp.find_tool(self.settings.ytdlp_path) is None:
            family, name = distro()  # one clear message instead of an error in every project
            text = tr("yt-dlp not found ({os}). Install it in a terminal:\n\n{cmd}", os=name,
                      cmd=install_command(family))
            if auto:
                self.notify(tr("Check for new videos"), text)
            else:
                QMessageBox.warning(self, "yt-dlp", text)
            return
        self.check_auto = auto
        self.check_session = []
        self.check_unchecked = [] if auto else [p for p in projects if not p.can_check]
        for p in projects:
            if p.can_check:
                job = CheckJob(self.settings, p)
                if self.queue.submit(job):
                    self.check_session.append(job)
                    self.status_text[p.folder] = tr("checking…")
        self.refresh_projects()
        if not self.check_session:
            self.check_session = None
            if not auto:
                self._show_check_results([])

    def _show_check_results(self, checks: list[CheckJob]) -> None:
        dlg = CheckDialog(checks, self.check_unchecked, self)
        if dlg.exec():
            for p, plan in dlg.plan:
                if plan is None:
                    self.queue.submit(ScriptJob(self.settings, p))
                else:
                    self.download_project(p, plan, p.audio_format if dlg.as_audio else "")
        self.refresh_projects()

    def open_settings(self, tab: int = 0) -> None:
        if not self.isVisible():
            self.show_window()
        SettingsDialog(self.settings, self, tab).exec()
        self.queue.pump()
        self._update_tray_tooltip()

    def open_help(self) -> None:
        if DOCS.exists():
            open_path(DOCS)
        else:
            QMessageBox.information(self, tr("Help"), tr("See README.md and the docs folder next to the program."))

    def update_ytdlp(self) -> None:
        family, name = distro()
        exe = ytdlp.find_tool(self.settings.ytdlp_path) or ""
        if not exe:
            QMessageBox.warning(self, "yt-dlp", tr("yt-dlp not found ({os}). Install it in a terminal:\n\n{cmd}",
                                                  os=name, cmd=install_command(family)))
            return
        low = exe.lower()
        if not IS_WINDOWS and low.startswith("/usr/") and not low.startswith("/usr/local/"):
            QMessageBox.information(self, "yt-dlp", tr("yt-dlp is installed as a {os} package.\n"
                                                      "Update it in a terminal:\n\n{cmd}",
                                                      os=name, cmd=system_update_command(family)))
            return
        self.queue.submit(UpdateYtdlpJob(self.settings, exe, winget=IS_WINDOWS and "winget" in low))

    # ================================================================ jobs
    def _job_added(self, job: Job) -> None:
        r = self.jtable.rowCount()
        self.jtable.insertRow(r)
        self.job_rows[job.id] = r
        self.jtable.setItem(r, 0, QTableWidgetItem(job.project.name if job.project else "—"))
        it = QTableWidgetItem(job.title)
        it.setData(Qt.ItemDataRole.UserRole, job.id)
        self.jtable.setItem(r, 1, it)
        bar = QProgressBar()
        bar.setRange(0, 1000)
        bar.setTextVisible(True)
        self.jtable.setCellWidget(r, 2, bar)
        self.jtable.setItem(r, 3, QTableWidgetItem(state_label(job.state)))
        self.jtable.setItem(r, 4, QTableWidgetItem(""))
        job.line.connect(self._job_line)
        self._job_changed(job)
        if self.jtable.rowCount() == 1:
            self.jtable.selectRow(0)

    def _job_changed(self, job: Job) -> None:
        r = self.job_rows.get(job.id)
        if r is None:
            return
        bar: QProgressBar = self.jtable.cellWidget(r, 2)
        if job.state == RUNNING and job.percent is None:
            bar.setRange(0, 0)  # busy indicator
        else:
            bar.setRange(0, 1000)
            bar.setValue(int((job.percent or 0) * 10))
            bar.setFormat(f"{job.percent or 0:.1f}%")
        state = state_label(job.state)
        if job.browser and job.state == RUNNING:
            state += f" (cookies: {job.browser})"
        self.jtable.item(r, 3).setText(state)
        self.jtable.item(r, 4).setText(job.detail)
        color = {FAILED: Qt.GlobalColor.red, DONE: Qt.GlobalColor.darkGreen}.get(job.state)
        if color:
            self.jtable.item(r, 3).setForeground(color)

    def _job_line(self, job: Job, text: str) -> None:
        if job is self.current_log_job:
            self.log.appendPlainText(text)

    def _job_selected(self) -> None:
        rows = self.jtable.selectionModel().selectedRows()
        if not rows:
            return
        jid = self.jtable.item(rows[0].row(), 1).data(Qt.ItemDataRole.UserRole)
        job = next((j for j in self.queue.jobs if j.id == jid), None)
        self.current_log_job = job
        self.log.setPlainText("\n".join(job.log) if job else "")
        self.log.moveCursor(self.log.textCursor().MoveOperation.End)

    def _job_finished(self, job: Job) -> None:
        if job.project:
            folder = job.project.folder
            if isinstance(job, CheckJob):
                self.status_text[folder] = tr("check failed") if job.error else tr("new: {n}", n=job.new_count)
            else:
                self.status_text[folder] = {DONE: tr("updated"), FAILED: tr("finished with errors")}.get(
                    job.state, state_label(job.state))
                if job.rate_limited:
                    self.status_text[folder] = tr("rate-limited (HTTP 429), try again later")
        if (isinstance(job, DownloadJob) and job.project.media == "both" and not job.audio and job.done_ids
                and job.state in (DONE, FAILED)):
            self.queue.submit(ConvertJob(self.settings, job.project, job.project.audio_format, job.done_ids))
        if isinstance(job, (CommandJob, UpdateYtdlpJob)):
            self._show_tool_versions()
        self.refresh_projects()
        if self.check_session is not None and job in self.check_session:
            if all(j.state not in (PENDING, RUNNING) for j in self.check_session):
                checks = [j for j in self.check_session if j.state != "cancelled"]
                self.check_session = None
                if self.check_auto:
                    self.check_auto = False
                    self._auto_check_done(checks)
                else:
                    self._show_check_results(checks)
        if self.auto_jobs and job in self.auto_jobs and all(j.state not in (PENDING, RUNNING)
                                                            for j in self.auto_jobs):
            self._auto_jobs_finished()

    def stop_selected_job(self) -> None:
        if self.current_log_job:
            self.current_log_job.cancel()

    def clear_finished(self) -> None:
        self.queue.clear_finished()
        self.jtable.setRowCount(0)
        self.job_rows.clear()
        jobs = list(self.queue.jobs)
        self.queue.jobs = []
        for j in jobs:
            try:
                j.line.disconnect(self._job_line)
            except (RuntimeError, TypeError):
                pass
            self.queue.jobs.append(j)
            self._job_added(j)
        self.log.clear()
        self.current_log_job = None

    # ================================================================ misc
    def _show_tool_versions(self) -> None:
        exe = ytdlp.find_tool(self.settings.ytdlp_path)
        ver = tr("not found")
        if exe:
            try:
                kw = {"creationflags": subprocess.CREATE_NO_WINDOW} if IS_WINDOWS else {}
                ver = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=20, **kw).stdout.strip()
            except (OSError, subprocess.SubprocessError):
                ver = "?"
        ff = tr("found") if ytdlp.ffmpeg_available() else tr("NOT FOUND")
        self.tools_label.setText(f"yt-dlp: {ver} · ffmpeg: {ff}")

    def restore_geometry(self) -> None:
        if self.settings.window_geometry:
            self.restoreGeometry(QByteArray.fromBase64(self.settings.window_geometry.encode()))

    def closeEvent(self, e: QCloseEvent) -> None:
        self.settings.window_geometry = bytes(self.saveGeometry().toBase64()).decode()
        if not self._quitting and self.tray and self.settings.close_to_tray:
            # Keep running in the tray: automatic checks and downloads continue.
            self.settings.save()
            self.hide()
            e.ignore()
            if not self._tray_hint_shown:
                self._tray_hint_shown = True
                self.tray.showMessage("yt-dnld", tr("yt-dnld keeps running in the tray. Right-click the icon "
                                                    "to quit."), app_icon(), 8000)
            return
        if self.queue.running():
            r = QMessageBox.question(self, tr("Quit"), tr("Jobs are still running. Stop them and quit?\n"
                                                          "Unfinished downloads resume next time."))
            if r != QMessageBox.StandardButton.Yes:
                e.ignore()
                return
            self.queue.cancel_all()
        self.settings.save()
        if self.tray:
            self.tray.hide()
        e.accept()
        QTimer.singleShot(0, QApplication.quit)
