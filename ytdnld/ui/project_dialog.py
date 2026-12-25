"""Project dialog: create from URLs, or edit an existing project."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout,
                               QGroupBox, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPlainTextEdit,
                               QPushButton, QToolButton, QVBoxLayout, QWidget)

from ..config import DEFAULT_BROWSERS, Settings
from ..i18n import tr
from ..project import Project, Source, normalize_url, suggest_folder_name
from .common import audio_formats, min_qualities, qualities


def kind_label(kind: str) -> str:
    return {"channel": tr("channel"), "playlist": tr("playlist"), "video": tr("video"), "boosty": tr("blog / tags"),
            "site": tr("channel/playlist (via yt-dlp)"), "other": tr("not a URL?")}.get(kind, kind)


def sources_to_text(sources: list[Source]) -> str:
    lines = []
    for s in sources:
        extra = [s.archive, s.video_dir] if s.video_dir else ([s.archive] if s.archive else [])
        lines.append(" | ".join([s.url, *extra]))
    return "\n".join(lines)


def text_to_sources(text: str) -> list[Source]:
    """One source per line: `url [| archive file [| video folder]]`."""
    out = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = [x.strip() for x in line.split("|")] + ["", ""]
        out.append(Source(normalize_url(parts[0]), parts[1], parts[2]))
    return out


def _combo(items, current) -> QComboBox:
    c = QComboBox()
    for value, label in items:
        c.addItem(label, value)
    i = c.findData(current)
    c.setCurrentIndex(i if i >= 0 else 0)
    return c


class ProjectDialog(QDialog):
    """new=True: create (pick a folder; several projects at once are possible)."""

    def __init__(self, settings: Settings, project: Project | None = None, new: bool = False,
                 parent: QWidget | None = None):
        super().__init__(parent)
        self.settings = settings
        self.new = new
        self.setWindowTitle(tr("New project") if new else tr("Project: {name}", name=project.name if project else ""))
        self.resize(760, 600)
        p = project or Project(folder="", quality=settings.default_quality, min_quality=settings.default_min_quality,
                               subs_langs=settings.default_subs)
        self.project = p

        lay = QVBoxLayout(self)
        form = QFormLayout()
        lay.addLayout(form)

        self.urls = QPlainTextEdit(sources_to_text(p.sources))
        self.urls.setPlaceholderText(tr(
            "Channel and playlist URLs, one per line: YouTube, Boosty, VK, Rutube, Vimeo, Twitch\n"
            "and any other site supported by yt-dlp.\n"
            "https://www.youtube.com/@channel\n"
            "https://www.youtube.com/playlist?list=...\n"
            "https://boosty.to/blog?postsTagsIds=1,2"))
        self.urls.setMinimumHeight(110)
        form.addRow(tr("URLs:"), self.urls)
        self.kinds = QLabel()
        self.kinds.setWordWrap(True)
        form.addRow("", self.kinds)
        self.urls.textChanged.connect(self._update_kinds)

        self.media = _combo([("video", tr("Video")), ("audio", tr("Audio only")),
                             ("both", tr("Video + audio file"))], p.media)
        self.media.setToolTip(tr("Audio only — for podcasts, lectures and music. Quality and subtitles are ignored.\n"
                                 "Video + audio file — the audio is made from the downloaded video, nothing is "
                                 "downloaded twice."))
        self.audio_format = _combo(audio_formats(), p.audio_format)
        self.audio_format.setToolTip(tr("m4a and opus keep the original YouTube sound without re-encoding; "
                                        "mp3 plays on any device."))
        self.audio_label = QLabel(tr("Audio format:"))
        r0 = QHBoxLayout()
        r0.addWidget(self.media)
        r0.addSpacing(12)
        r0.addWidget(self.audio_label)
        r0.addWidget(self.audio_format)
        r0.addStretch()
        form.addRow(tr("Download:"), r0)
        self.media.currentIndexChanged.connect(self._media_changed)

        self.name = QLineEdit(p.name)
        self.name.setPlaceholderText(tr("default: folder name"))
        form.addRow(tr("Name:"), self.name)

        row = QHBoxLayout()
        self.folder = QLineEdit(p.folder)
        self.folder.setReadOnly(not new)
        btn = QPushButton(tr("Browse…"))
        btn.clicked.connect(self._browse)
        btn.setEnabled(new)
        row.addWidget(self.folder)
        row.addWidget(btn)
        form.addRow(tr("Project folder:"), row)

        self.split = QCheckBox(tr("A separate project for each URL (sub-folders of the chosen folder)"))
        self.start_now = QCheckBox(tr("Start downloading right away"))
        self.start_now.setChecked(True)
        if new:
            form.addRow("", self.split)
            form.addRow("", self.start_now)

        # ---- mode ----
        self.mode = _combo([("builtin", tr("Download with yt-dnld")),
                            ("script", tr("Run the project's own script (custom logic)"))], p.mode)
        form.addRow(tr("Downloading:"), self.mode)
        self.script_win = QLineEdit(p.script_windows)
        self.script_lin = QLineEdit(p.script_linux)
        self.script_win.setPlaceholderText(tr("e.g. update.ps1"))
        self.script_lin.setPlaceholderText(tr("e.g. update.sh"))
        self.script_rows = [(tr("Windows script:"), self.script_win), (tr("Linux script:"), self.script_lin)]
        for label, w in self.script_rows:
            form.addRow(label, w)
        self.mode.currentIndexChanged.connect(self._mode_changed)

        # ---- quality & subtitles ----
        self.box = QGroupBox(tr("Download options"))
        f2 = QFormLayout(self.box)
        self.quality = _combo(qualities(), p.quality)
        f2.addRow(tr("Preferred quality (max):"), self.quality)
        self.min_quality = _combo(min_qualities(), p.min_quality)
        self.min_quality.setToolTip(tr("Never lower than this. If missing, the nearest higher quality is used; if the "
                                       "video has nothing at this level or above, the best available (e.g. 480p)."))
        f2.addRow(tr("Minimum quality:"), self.min_quality)
        self.container = QComboBox()
        self.container.addItems(["mp4", "mkv"])
        self.container.setCurrentText(p.container or "mp4")
        f2.addRow(tr("Container:"), self.container)
        self.sponsor = _combo([("", tr("Off")), ("mark", tr("Mark as chapters")),
                               ("remove", tr("Cut out sponsors, self-promotion and “subscribe” reminders"))],
                              p.sponsorblock)
        self.sponsor.setToolTip(tr("SponsorBlock (YouTube): segments reported by viewers. Cutting needs ffmpeg."))
        f2.addRow(tr("SponsorBlock:"), self.sponsor)
        self.shorts = QCheckBox(tr("Shorts"))
        self.shorts.setChecked(p.include_shorts)
        self.streams = QCheckBox(tr("Past live streams"))
        self.streams.setChecked(p.include_streams)
        r3 = QHBoxLayout()
        r3.addWidget(self.shorts)
        r3.addWidget(self.streams)
        r3.addStretch()
        tabs_lbl = tr("YouTube channels also:")
        f2.addRow(tabs_lbl, r3)
        self.subs = QLineEdit(p.subs_langs)
        self.subs.setPlaceholderText(tr("en,ru — empty for no subtitles"))
        f2.addRow(tr("Subtitles:"), self.subs)
        self.embed_subs = QCheckBox(tr("Embed subtitles"))
        self.embed_subs.setChecked(p.embed_subs)
        self.embed_thumb = QCheckBox(tr("Embed thumbnail"))
        self.embed_thumb.setChecked(p.embed_thumbnail)
        r2 = QHBoxLayout()
        r2.addWidget(self.embed_subs)
        r2.addWidget(self.embed_thumb)
        r2.addStretch()
        f2.addRow("", r2)
        self.cookies = QComboBox()
        self.cookies.addItem(tr("Auto: no cookies; on an error try installed browsers"), "")
        self.cookies.addItem(tr("Never use cookies"), "none")
        for b in dict.fromkeys(DEFAULT_BROWSERS + list(settings.cookie_browsers)):
            self.cookies.addItem(tr("Always from browser: {b}", b=b), b)
        i = self.cookies.findData(p.cookies_browser or "")
        self.cookies.setCurrentIndex(i if i >= 0 else 0)
        f2.addRow(tr("Cookies:"), self.cookies)
        lay.addWidget(self.box)

        # ---- advanced (collapsed) ----
        self.adv_btn = QToolButton()
        self.adv_btn.setText(tr("Advanced"))
        self.adv_btn.setCheckable(True)
        self.adv_btn.setStyleSheet("QToolButton { border: none; font-weight: bold; }")
        self.adv = QWidget()
        f3 = QFormLayout(self.adv)
        f3.setContentsMargins(0, 0, 0, 0)
        self.archive = QLineEdit(p.archive)
        self.archive.setToolTip(tr("yt-dlp --download-archive file: IDs of downloaded videos, so they are never "
                                   "downloaded twice."))
        f3.addRow(tr("Archive file:"), self.archive)
        self.video_dir = QLineEdit(p.video_dir)
        self.video_dir.setPlaceholderText(tr("empty — the project folder itself"))
        self.video_dir.setToolTip(tr("Base folder for videos inside the project. New projects don't need it: videos "
                                     "go into a sub-folder named after the channel or playlist. Imported projects "
                                     "keep their existing folder (e.g. “videos”)."))
        f3.addRow(tr("Video folder:"), self.video_dir)
        self.audio_dir = QLineEdit(p.audio_dir)
        self.audio_dir.setPlaceholderText(tr("empty — the project folder itself"))
        self.audio_dir.setToolTip(tr("Folder for audio files inside the project, with the same sub-folders as for videos."))
        f3.addRow(tr("Audio folder:"), self.audio_dir)
        self.template = QLineEdit(p.output_template)
        self.template.setPlaceholderText(tr("auto: channel/date - title [id]; playlist/number - title [id]"))
        f3.addRow(tr("File name template:"), self.template)
        self.extra = QLineEdit(p.extra_args)
        self.extra.setPlaceholderText(tr("extra yt-dlp arguments"))
        f3.addRow(tr("Extra arguments:"), self.extra)
        self.note = QPlainTextEdit(p.note)
        self.note.setPlaceholderText(tr("Note"))
        self.note.setMaximumHeight(50)
        f3.addRow(tr("Note:"), self.note)
        self.adv_btn.toggled.connect(self._toggle_adv)
        lay.addWidget(self.adv_btn)
        lay.addWidget(self.adv)
        # open "Advanced" for imported projects with custom folders/templates, closed otherwise
        self.adv_btn.setChecked(bool(not new and (p.video_dir or p.output_template or p.extra_args)))
        self._toggle_adv(self.adv_btn.isChecked())

        lay.addStretch()
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(self._accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        self._update_kinds()
        self._mode_changed()
        self._media_changed()

    def _toggle_adv(self, on: bool) -> None:
        self.adv.setVisible(on)
        self.adv_btn.setText(("▾ " if on else "▸ ") + tr("Advanced"))
        self.adjustSize()

    def _media_changed(self) -> None:
        video = self.media.currentData() != "audio"
        self.audio_format.setEnabled(self.media.isEnabled() and self.media.currentData() != "video")
        self.audio_label.setEnabled(self.audio_format.isEnabled())
        for w in (self.quality, self.min_quality, self.container, self.subs, self.embed_subs):
            w.setEnabled(video)

    def _mode_changed(self) -> None:
        script = self.mode.currentData() == "script"
        self.box.setEnabled(not script)
        self.media.setEnabled(not script)  # the script decides what it downloads
        self._media_changed()
        self.box.setTitle(tr("Download options") + ("" if not script else " " + tr("(used only by yt-dnld)")))

    def _browse(self) -> None:
        d = QFileDialog.getExistingDirectory(self, tr("Project folder"), self.folder.text() or str(Path.home()))
        if d:
            self.folder.setText(d)

    def _update_kinds(self) -> None:
        srcs = text_to_sources(self.urls.toPlainText())
        self.kinds.setText("; ".join(f"{s.host}: {kind_label(s.kind)}" for s in srcs) if srcs else "")

    def _fill(self, p: Project) -> None:
        p.mode = self.mode.currentData()
        p.script_windows = self.script_win.text().strip()
        p.script_linux = self.script_lin.text().strip()
        p.quality = self.quality.currentData()
        p.min_quality = self.min_quality.currentData()
        p.container = self.container.currentText()
        p.subs_langs = self.subs.text().strip()
        p.embed_subs = self.embed_subs.isChecked()
        p.embed_thumbnail = self.embed_thumb.isChecked()
        p.media = self.media.currentData()
        p.audio_format = self.audio_format.currentData()
        p.audio_dir = self.audio_dir.text().strip()
        p.sponsorblock = self.sponsor.currentData()
        p.include_shorts = self.shorts.isChecked()
        p.include_streams = self.streams.isChecked()
        p.archive = self.archive.text().strip() or "archive.txt"
        p.video_dir = self.video_dir.text().strip()
        p.output_template = self.template.text().strip()
        p.extra_args = self.extra.text().strip()
        p.cookies_browser = self.cookies.currentData()
        p.note = self.note.toPlainText().strip()

    def _accept(self) -> None:
        srcs = text_to_sources(self.urls.toPlainText())
        folder = self.folder.text().strip()
        if not folder:
            QMessageBox.warning(self, tr("Project"), tr("Choose the project folder."))
            return
        if self.new and not srcs:
            QMessageBox.warning(self, tr("Project"), tr("Add at least one URL."))
            return
        if self.mode.currentData() == "script" and not (self.script_win.text().strip() or self.script_lin.text().strip()):
            QMessageBox.warning(self, tr("Project"), tr("Set the update script for the “script” mode."))
            return
        self.result_projects: list[Project] = []
        if self.new and self.split.isChecked() and len(srcs) > 1:
            base = self.name.text().strip()
            for s in srcs:
                sub = suggest_folder_name(s.url)
                p = Project(folder=str(Path(folder) / sub), name=f"{base} {sub}" if base else sub, sources=[s])
                self._fill(p)
                self.result_projects.append(p)
        else:
            p = self.project
            p.folder = folder
            p.name = self.name.text().strip() or Path(folder).name
            p.sources = srcs
            self._fill(p)
            self.result_projects.append(p)
        self.accept()
