"""Private and removed videos: no failed job, no endless retries, no "new" reports."""
import sys
import textwrap

import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import QEventLoop, QTimer  # noqa: E402
from PySide6.QtWidgets import QApplication, QPushButton  # noqa: E402

from ytdnld import jobs, ytdlp  # noqa: E402
from ytdnld.catalog import DOWNLOADED, NEW, UNAVAILABLE, Catalog  # noqa: E402
from ytdnld.config import Settings  # noqa: E402
from ytdnld.project import Project, Source  # noqa: E402

PL = "https://www.youtube.com/playlist?list=PL1234567890"
A, B = "a" * 11, "b" * 11
PRIVATE = (f"ERROR: [youtube] {A}: Private video. If the owner of this video has granted you access, please sign in. "
           "Use --cookies-from-browser or --cookies for the authentication.")
PRIVATE2 = f"ERROR: [youtube] {A}: Video unavailable. This video is private"


def test_split():
    gone, rest = ytdlp.split_unavailable("\n".join([
        PRIVATE, f"ERROR: [youtube] {B}: Video unavailable. This video has been removed by the uploader",
        "WARNING: private video"]))
    assert gone == {A: True, B: False} and not rest
    for line in (f"ERROR: [youtube] {A}: Sign in to confirm you're not a bot",
                 f"ERROR: [youtube] {A}: Video unavailable. This content isn't available, try again later.",
                 f"ERROR: [youtube] {A}: Video unavailable. The uploader has not made this video available in your country",
                 "ERROR: [youtube:tab] PL1: This playlist is private", "ERROR: unable to write"):
        assert ytdlp.split_unavailable(line) == ({}, line)


@pytest.fixture
def run(tmp_path, monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    QApplication.instance() or QApplication([])

    def go(no_cookies, firefox=None, chrome=None):
        """Each argument: lines printed by yt-dlp for that browser. Returns (job, list of browsers tried)."""
        fake, calls = tmp_path / "fake.py", tmp_path / "calls.txt"
        calls.unlink(missing_ok=True)
        fake.write_text(textwrap.dedent(f"""
            import sys
            b = sys.argv[1] if len(sys.argv) > 1 else ""
            open({str(calls)!r}, "a").write((b or "-") + " ")
            lines = {{"": {no_cookies!r}, "firefox": {firefox!r}, "chrome": {chrome!r}}}[b] or []
            print("\\n".join(lines), file=sys.stderr); sys.exit(1 if lines else 0)
        """), encoding="utf-8")
        monkeypatch.setattr(ytdlp, "ytdlp_exe", lambda _c: sys.executable)
        monkeypatch.setattr(ytdlp, "download_args", lambda p, s, d, browser, *a: [str(fake)] + ([browser] if browser else []))
        monkeypatch.setattr(ytdlp, "detect_browsers", lambda order: ["firefox", "chrome"])
        p = Project(folder=str(tmp_path), name="t", sources=[Source(PL)])
        cat = Catalog.for_project(p)
        for vid in (A, B):
            cat.set_info(vid, source=PL).status = NEW
        cat.save()
        s = Settings()
        s._path = tmp_path / "s.json"
        job = jobs.DownloadJob(s, p, p.sources[0])
        loop = QEventLoop()
        job.finished.connect(lambda *_: loop.quit())
        QTimer.singleShot(20000, loop.quit)
        QTimer.singleShot(0, job.start)
        loop.exec()
        return job, calls.read_text().split(), Catalog.for_project(p).entries
    return go


def test_private_is_tried_once_with_cookies(run):
    job, calls, cat = run([PRIVATE], [PRIVATE2])
    assert job.state == jobs.DONE and calls == ["-", "firefox"], "\n".join(job.log)
    assert cat[A].status == UNAVAILABLE and cat[B].status == NEW
    assert "1" in job.detail.split("·")[1] and not job.project.cookies_browser


def test_private_with_unreadable_cookies(run):
    fail = ["ERROR: Could not copy Chrome cookie database"]
    job, calls, cat = run([PRIVATE], fail, fail)
    assert job.state == jobs.DONE and calls == ["-", "firefox", "chrome"] and cat[A].status == UNAVAILABLE


def test_private_opened_by_cookies(run):
    job, _calls, cat = run([PRIVATE], [])
    assert job.state == jobs.DONE and not job.unavailable and cat[A].status == NEW


def test_removed_needs_no_cookies(run):
    job, calls, cat = run([f"ERROR: [youtube] {A}: Video unavailable"])
    assert job.state == jobs.DONE and calls == ["-"] and cat[A].status == UNAVAILABLE


def test_other_errors_still_fail(run):
    job, _calls, cat = run([PRIVATE, f"ERROR: [youtube] {B}: Requested format is not available"])
    assert job.state == jobs.FAILED and cat[A].status == UNAVAILABLE and cat[B].status == NEW


def test_listing(tmp_path):
    cat = Catalog(tmp_path / "v.csv")
    item = {"id": A, "title": "[Private video]"}
    assert cat.apply_listing([item], set()) and cat.entries[A].title == ""
    cat.entries[A].status = UNAVAILABLE
    assert not cat.apply_listing([item], set())
    assert cat.apply_listing([{"id": A, "title": "Published"}], set())  # opened by the owner
    cat.entries[A].status = UNAVAILABLE
    assert not cat.apply_listing([{"id": A, "title": "Published"}], set())  # no endless loop
    cat.apply_listing([item], {A})
    assert cat.entries[A].status == DOWNLOADED


def test_enter_does_not_download(tmp_path, monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    from types import SimpleNamespace
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from ytdnld.ui.check_dialog import CheckDialog
    p = Project(folder=str(tmp_path), name="1", sources=[Source(PL)])
    dlg = CheckDialog([SimpleNamespace(project=p, new={PL: [{"id": A, "title": "a"}]}, new_count=1, error="")], [])
    dlg.show()
    app.processEvents()
    assert [b.text() for b in dlg.findChildren(QPushButton) if b.isDefault()] == ["Close"]
    QTest.keyClick(dlg.focusWidget() or dlg, Qt.Key.Key_Return)
    assert not dlg.isVisible() and not dlg.plan
