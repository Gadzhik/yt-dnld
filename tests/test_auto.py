"""Automatic checks, notifications and the new project options."""
import json
from datetime import datetime
from pathlib import Path

import pytest

from ytdnld import notify, ytdlp
from ytdnld.project import Project, Source
from ytdnld.schedule import in_window, is_due, next_check, parse_window

NOW = datetime(2026, 12, 6, 14, 30)


def test_due():
    assert not is_due("2026-12-06 12:00", 6, NOW)
    assert is_due("2026-12-06 08:30", 6, NOW)
    assert is_due("", 6, NOW)  # never checked
    assert is_due("2027-01-01 00:00", 6, NOW)  # clock went back
    assert not is_due("", 0, NOW)  # off
    assert next_check("2026-12-06 12:00", 6, NOW) == datetime(2026, 12, 6, 18, 0)


def test_window():
    assert parse_window("01:00-07:00") is not None and parse_window("25:00-07:00") is None
    assert parse_window("bad") is None
    assert in_window("01:00-07:00", datetime(2026, 1, 1, 3, 0))
    assert not in_window("01:00-07:00", datetime(2026, 1, 1, 7, 0))
    assert in_window("23:00-06:00", datetime(2026, 1, 1, 23, 30))  # crosses midnight
    assert in_window("23:00-06:00", datetime(2026, 1, 1, 2, 0))
    assert not in_window("23:00-06:00", datetime(2026, 1, 1, 12, 0))
    assert in_window("", NOW)  # no window = any time


def test_notify_requests():
    url, data, headers = notify.ntfy_request("https://ntfy.sh/topic", "Новых видео: 3", "a: 1")
    assert url == "https://ntfy.sh/topic" and data == "a: 1".encode()
    headers["Title"].encode("latin-1")  # non-latin titles are RFC 2047 encoded
    url, data, _ = notify.telegram_request("123:abc", "42", "T", "x")
    assert url == "https://api.telegram.org/bot123:abc/sendMessage"
    assert json.loads(data) == {"chat_id": "42", "text": "T\nx", "disable_web_page_preview": True}


def test_active_sources():
    p = Project(folder="x", sources=[Source("https://www.youtube.com/@abc/videos", "a.txt", "v"),
                                     Source("https://www.youtube.com/playlist?list=PL1234567890")])
    assert [s.url for s in p.active_sources] == [s.url for s in p.sources]
    p.include_shorts = p.include_streams = True
    extra = p.active_sources[1:3]
    assert [s.url for s in extra] == ["https://www.youtube.com/@abc/shorts", "https://www.youtube.com/@abc/streams"]
    assert all(s.archive == "a.txt" and s.video_dir == "v" for s in extra)
    assert len(p.active_sources) == 4


def test_audio_and_sponsorblock_args(tmp_path):
    p = Project(folder=str(tmp_path), sources=[Source("https://www.youtube.com/@abc/videos")],
                media="audio", audio_format="mp3", sponsorblock="remove")
    a = ytdlp.download_args(p, p.sources[0], tmp_path / "d.tsv")
    assert a[a.index("-f") + 1] == "ba/b" and a[a.index("--audio-format") + 1] == "mp3"
    assert "--merge-output-format" not in a and "--write-subs" not in a
    assert a[a.index("--sponsorblock-remove") + 1] == ytdlp.SPONSORBLOCK_REMOVE
    p.media, p.sponsorblock = "video", "mark"
    a = ytdlp.download_args(p, p.sources[0], tmp_path / "d.tsv")
    assert "--merge-output-format" in a and a[a.index("--sponsorblock-mark") + 1] == "all"


# ---------------------------------------------------------------- main window automation
@pytest.fixture
def window(tmp_path, monkeypatch):
    pytest.importorskip("PySide6")
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    from ytdnld.config import Settings
    from ytdnld.ui.main_window import MainWindow
    folder = tmp_path / "proj"
    folder.mkdir()
    p = Project(folder=str(folder), name="Demo", sources=[Source("https://www.youtube.com/@abc/videos")])
    p.save()
    s = Settings()
    s._path = tmp_path / "settings.json"
    s.projects = [str(folder)]
    w = MainWindow(s)
    w.auto_timer.stop()
    sent = []
    monkeypatch.setattr(w, "notify", lambda title, text: sent.append((title, text)))
    monkeypatch.setattr(ytdlp, "find_tool", lambda name: name)  # CI has no yt-dlp
    submitted = []
    monkeypatch.setattr(w.queue, "submit", lambda job: submitted.append(job) or True)
    yield w, sent, submitted
    w._quitting = True
    w.settings.close_to_tray = False
    app.processEvents()


def _fake_check(w):
    from ytdnld.jobs import CheckJob
    c = CheckJob(w.settings, w.projects[0])
    c.new = {w.projects[0].sources[0].url: [{"id": "a" * 11, "title": "New one"}]}
    return c


def test_auto_check_notify_only(window):
    w, sent, submitted = window
    w.settings.auto_download = "off"
    w._auto_check_done([_fake_check(w)])
    assert sent and "1" in sent[0][0] and "Demo: 1" in sent[0][1]
    assert not submitted and w.auto_results_open


def test_auto_check_downloads(window):
    w, sent, submitted = window
    w.settings.auto_download = "always"
    w._auto_check_done([_fake_check(w)])
    assert len(submitted) == 1 and type(submitted[0]).__name__ == "DownloadJob"
    assert submitted[0].only is None  # everything new per the archive


def test_auto_check_waits_for_window(window, monkeypatch):
    w, sent, submitted = window
    import ytdnld.ui.main_window as mw
    w.settings.auto_download = "window"
    w.settings.download_window = "01:00-02:00"
    monkeypatch.setattr(mw, "datetime", type("D", (), {"now": staticmethod(lambda: datetime(2026, 1, 1, 12, 0))}))
    w._auto_check_done([_fake_check(w)])
    assert w.pending_auto_download and not submitted
    monkeypatch.setattr(mw, "datetime", type("D", (), {"now": staticmethod(lambda: datetime(2026, 1, 1, 1, 30))}))
    w.settings.auto_check_hours = 0
    w._tick()
    assert not w.pending_auto_download and len(submitted) == 1


def test_switching_off_cancels_waiting_download(window):
    w, sent, submitted = window
    w.settings.auto_download, w.settings.download_window, w.settings.auto_check_hours = "window", "", 0
    w.auto_results, w.pending_auto_download = [_fake_check(w)], True
    w.settings.auto_paused = True
    w._tick()
    assert w.pending_auto_download and not submitted  # paused: keeps waiting
    w.settings.auto_paused, w.settings.auto_download = False, "off"
    w._tick()
    assert not submitted and not w.pending_auto_download and w.auto_results_open


def test_check_without_ytdlp(window, monkeypatch):
    w, sent, submitted = window
    monkeypatch.setattr(ytdlp, "find_tool", lambda name: None)
    w._start_check(w.projects, auto=True)
    assert len(sent) == 1 and "yt-dlp" in sent[0][1]
    assert not submitted and w.check_session is None


def test_failed_check_keeps_last_check(tmp_path):
    from ytdnld.config import Settings
    from ytdnld.jobs import CheckJob
    p = Project(folder=str(tmp_path), name="x", last_check="2026-01-01 10:00",
                sources=[Source("https://www.youtube.com/@abc/videos")])
    c = CheckJob(Settings(), p)
    c.failed_steps = 1
    c.on_finish()
    assert c.error and p.last_check == "2026-01-01 10:00"
    c = CheckJob(Settings(), p)
    c.on_finish()
    assert not c.error and p.last_check != "2026-01-01 10:00"


def test_timer_starts_auto_check(window, monkeypatch):
    w, sent, submitted = window
    w.settings.auto_check_hours = 6
    w.settings.last_auto_check = ""
    w._tick()
    assert w.check_auto and w.check_session and w.settings.last_auto_check
    assert type(submitted[0]).__name__ == "CheckJob"
