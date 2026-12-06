"""Global settings."""
from __future__ import annotations

from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QLabel, QLineEdit,
                               QMessageBox, QSpinBox)

from ..config import Settings
from ..i18n import LANGUAGES, tr
from ..ytdlp import detect_browsers
from .common import min_qualities, qualities


def _combo(items, current, fallback: int = 0) -> QComboBox:
    c = QComboBox()
    for value, label in items:
        c.addItem(label, value)
    i = c.findData(current)
    c.setCurrentIndex(i if i >= 0 else fallback)
    return c


class SettingsDialog(QDialog):
    def __init__(self, settings: Settings, parent=None):
        super().__init__(parent)
        self.settings = settings
        self.setWindowTitle(tr("Settings"))
        self.resize(600, 320)
        f = QFormLayout(self)

        self.language = _combo(list(LANGUAGES.items()), settings.language)
        f.addRow(tr("Language:"), self.language)

        self.parallel = QSpinBox()
        self.parallel.setRange(1, 8)
        self.parallel.setValue(settings.max_parallel)
        f.addRow(tr("Parallel downloads:"), self.parallel)

        self.fallback = QCheckBox(tr("On access errors (bot check, 403/429, age, sign-in) retry with browser cookies"))
        self.fallback.setChecked(settings.cookies_fallback)
        f.addRow(self.fallback)
        self.browsers = QLineEdit(", ".join(settings.cookie_browsers))
        f.addRow(tr("Browser order:"), self.browsers)
        found = detect_browsers(settings.cookie_browsers)
        lbl = QLabel(tr("Found on this computer: {list}", list=", ".join(found) if found else tr("none")) + "\n" +
                     tr("You must be signed in to the site in that browser. On Windows close Chrome/Edge before "
                        "downloading — otherwise their cookies can't be read; Firefox is more reliable."))
        lbl.setWordWrap(True)
        lbl.setContentsMargins(20, 0, 0, 0)
        f.addRow(lbl)  # full-width row: word wrap works reliably

        self.quality = _combo(qualities(), settings.default_quality, 3)
        f.addRow(tr("Quality for new projects:"), self.quality)
        self.min_quality = _combo(min_qualities(), settings.default_min_quality, 3)
        f.addRow(tr("Minimum quality:"), self.min_quality)
        self.subs = QLineEdit(settings.default_subs)
        f.addRow(tr("Subtitles for new projects:"), self.subs)
        self.ytdlp = QLineEdit(settings.ytdlp_path)
        f.addRow(tr("yt-dlp command:"), self.ytdlp)

        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(self._ok)
        bb.rejected.connect(self.reject)
        f.addRow(bb)

    def _ok(self) -> None:
        s = self.settings
        lang_changed = self.language.currentData() != s.language
        s.language = self.language.currentData()
        s.max_parallel = self.parallel.value()
        s.cookies_fallback = self.fallback.isChecked()
        s.cookie_browsers = [b.strip().lower() for b in self.browsers.text().split(",") if b.strip()]
        s.default_quality = self.quality.currentData()
        s.default_min_quality = self.min_quality.currentData()
        s.default_subs = self.subs.text().strip()
        s.ytdlp_path = self.ytdlp.text().strip() or "yt-dlp"
        s.save()
        if lang_changed:
            QMessageBox.information(self, tr("Settings"), tr("The language changes after restarting yt-dnld."))
        self.accept()
