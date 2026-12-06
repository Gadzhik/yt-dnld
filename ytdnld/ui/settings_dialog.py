"""Global settings: general, automatic checks, notifications."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QLabel,
                               QLineEdit, QMessageBox, QPushButton, QSpinBox, QTabWidget, QVBoxLayout, QWidget)

from .. import autostart, notify
from ..config import Settings
from ..i18n import LANGUAGES, tr
from ..schedule import parse_window
from ..ytdlp import detect_browsers
from .common import min_qualities, qualities


def _combo(items, current, fallback: int = 0) -> QComboBox:
    c = QComboBox()
    for value, label in items:
        c.addItem(label, value)
    i = c.findData(current)
    c.setCurrentIndex(i if i >= 0 else fallback)
    return c


def _hint(text: str) -> QLabel:
    lbl = QLabel(text)
    lbl.setWordWrap(True)
    lbl.setContentsMargins(20, 0, 0, 0)
    return lbl


class SettingsDialog(QDialog):
    def __init__(self, settings: Settings, parent=None, tab: int = 0):
        super().__init__(parent)
        self.settings = settings
        self.setWindowTitle(tr("Settings"))
        self.resize(640, 420)
        lay = QVBoxLayout(self)
        self.tabs = QTabWidget()
        lay.addWidget(self.tabs)
        self.tabs.addTab(self._general(), tr("General"))
        self.tabs.addTab(self._automatic(), tr("Automatic"))
        self.tabs.addTab(self._notifications(), tr("Notifications"))
        self.tabs.setCurrentIndex(tab)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(self._ok)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    # ---------------------------------------------------------------- tabs
    def _general(self) -> QWidget:
        s = self.settings
        w = QWidget()
        f = QFormLayout(w)
        self.language = _combo(list(LANGUAGES.items()), s.language)
        f.addRow(tr("Language:"), self.language)
        self.parallel = QSpinBox()
        self.parallel.setRange(1, 8)
        self.parallel.setValue(s.max_parallel)
        f.addRow(tr("Parallel downloads:"), self.parallel)
        self.fallback = QCheckBox(tr("On access errors (bot check, 403/429, age, sign-in) retry with browser cookies"))
        self.fallback.setChecked(s.cookies_fallback)
        f.addRow(self.fallback)
        self.browsers = QLineEdit(", ".join(s.cookie_browsers))
        f.addRow(tr("Browser order:"), self.browsers)
        found = detect_browsers(s.cookie_browsers)
        f.addRow(_hint(tr("Found on this computer: {list}", list=", ".join(found) if found else tr("none")) + "\n" +
                       tr("You must be signed in to the site in that browser. On Windows close Chrome/Edge before "
                          "downloading — otherwise their cookies can't be read; Firefox is more reliable.")))
        self.quality = _combo(qualities(), s.default_quality, 3)
        f.addRow(tr("Quality for new projects:"), self.quality)
        self.min_quality = _combo(min_qualities(), s.default_min_quality, 3)
        f.addRow(tr("Minimum quality:"), self.min_quality)
        self.subs = QLineEdit(s.default_subs)
        f.addRow(tr("Subtitles for new projects:"), self.subs)
        self.ytdlp = QLineEdit(s.ytdlp_path)
        f.addRow(tr("yt-dlp command:"), self.ytdlp)
        return w

    def _automatic(self) -> QWidget:
        s = self.settings
        w = QWidget()
        f = QFormLayout(w)
        self.auto_hours = _combo([(0, tr("Off")), (1, tr("every hour")), (3, tr("every 3 hours")),
                                  (6, tr("every 6 hours")), (12, tr("every 12 hours")), (24, tr("once a day"))],
                                 s.auto_check_hours, 3)
        f.addRow(tr("Check for new videos:"), self.auto_hours)
        self.auto_download = _combo([("off", tr("No — only notify")), ("always", tr("Yes, right away")),
                                     ("window", tr("Yes, but only during the hours below"))], s.auto_download)
        f.addRow(tr("Download new videos automatically:"), self.auto_download)
        self.window = QLineEdit(s.download_window)
        self.window.setPlaceholderText("01:00-07:00")
        f.addRow(tr("Download hours:"), self.window)
        f.addRow(_hint(tr("Videos found outside these hours are downloaded when the window opens. Projects with "
                          "their own script run it. Videos marked “skip” are never downloaded.")))
        self.close_to_tray = QCheckBox(tr("Closing the window keeps yt-dnld running in the tray"))
        self.close_to_tray.setChecked(s.close_to_tray)
        f.addRow(self.close_to_tray)
        self.autostart = QCheckBox(tr("Start yt-dnld (in the tray) when I log in"))
        self.autostart.setChecked(autostart.is_enabled())
        f.addRow(self.autostart)
        self.auto_download.currentIndexChanged.connect(self._auto_changed)
        self.auto_hours.currentIndexChanged.connect(self._auto_changed)
        self._auto_changed()
        return w

    def _notifications(self) -> QWidget:
        s = self.settings
        w = QWidget()
        f = QFormLayout(w)
        self.notify_desktop = QCheckBox(tr("Desktop notifications"))
        self.notify_desktop.setChecked(s.notify_desktop)
        f.addRow(self.notify_desktop)
        f.addRow(_hint(tr("Shown when an automatic check finds new videos and when automatic downloads finish.")))
        self.ntfy = QLineEdit(s.ntfy_url)
        self.ntfy.setPlaceholderText("https://ntfy.sh/my-secret-topic")
        f.addRow(tr("ntfy topic URL:"), self.ntfy)
        f.addRow(_hint(tr("Push notifications to your phone with the free ntfy app: subscribe to the same topic "
                          "there. Pick a hard-to-guess topic name — anyone who knows it can read it.")))
        self.tg_token = QLineEdit(s.telegram_token)
        self.tg_token.setPlaceholderText("123456789:AA…")
        self.tg_token.setEchoMode(QLineEdit.EchoMode.PasswordEchoOnEdit)
        f.addRow(tr("Telegram bot token:"), self.tg_token)
        self.tg_chat = QLineEdit(s.telegram_chat)
        self.tg_chat.setPlaceholderText("123456789")
        f.addRow(tr("Telegram chat ID:"), self.tg_chat)
        f.addRow(_hint(tr("Create a bot with @BotFather, send it any message, then open "
                          "https://api.telegram.org/bot<token>/getUpdates to find your chat ID.")))
        test = QPushButton(tr("Send a test notification"))
        test.clicked.connect(self._test)
        f.addRow("", test)
        return w

    # ---------------------------------------------------------------- actions
    def _auto_changed(self) -> None:
        on = self.auto_hours.currentData() != 0
        self.auto_download.setEnabled(on)
        self.window.setEnabled(on and self.auto_download.currentData() == "window")

    def _collect_notify(self) -> Settings:
        t = Settings()
        t.ntfy_url, t.telegram_token, t.telegram_chat = self.ntfy.text(), self.tg_token.text(), self.tg_chat.text()
        return t

    def _test(self) -> None:
        tmp = self._collect_notify()
        title, text = "yt-dnld", tr("Test notification: notifications work.")
        parent = self.parent()
        if self.notify_desktop.isChecked() and hasattr(parent, "notify_desktop"):
            parent.notify_desktop(title, text, force=True)
        if not notify.has_remote(tmp):
            if not self.notify_desktop.isChecked():
                QMessageBox.information(self, tr("Notifications"), tr("No notification service is set."))
            return
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            errors = notify.send_remote(tmp, title, text)
        finally:
            QApplication.restoreOverrideCursor()
        if errors:
            QMessageBox.warning(self, tr("Notifications"), tr("Could not send:") + "\n" + "\n".join(errors))
        else:
            QMessageBox.information(self, tr("Notifications"), tr("Sent. Check your phone."))

    def _ok(self) -> None:
        s = self.settings
        if self.auto_download.currentData() == "window" and parse_window(self.window.text()) is None:
            self.tabs.setCurrentIndex(1)
            QMessageBox.warning(self, tr("Settings"), tr("Download hours must look like 01:00-07:00."))
            return
        lang_changed = self.language.currentData() != s.language
        s.language = self.language.currentData()
        s.max_parallel = self.parallel.value()
        s.cookies_fallback = self.fallback.isChecked()
        s.cookie_browsers = [b.strip().lower() for b in self.browsers.text().split(",") if b.strip()]
        s.default_quality = self.quality.currentData()
        s.default_min_quality = self.min_quality.currentData()
        s.default_subs = self.subs.text().strip()
        s.ytdlp_path = self.ytdlp.text().strip() or "yt-dlp"
        s.auto_check_hours = self.auto_hours.currentData()
        s.auto_download = self.auto_download.currentData()
        s.download_window = self.window.text().strip() or "01:00-07:00"
        s.close_to_tray = self.close_to_tray.isChecked()
        s.notify_desktop = self.notify_desktop.isChecked()
        s.ntfy_url = self.ntfy.text().strip()
        s.telegram_token = self.tg_token.text().strip()
        s.telegram_chat = self.tg_chat.text().strip()
        s.save()
        if self.autostart.isChecked() != autostart.is_enabled():
            try:
                autostart.set_enabled(self.autostart.isChecked())
            except OSError as e:
                QMessageBox.warning(self, tr("Settings"), tr("Could not change autostart: {e}", e=e))
        if lang_changed:
            QMessageBox.information(self, tr("Settings"), tr("The language changes after restarting yt-dnld."))
        self.accept()
