"""End to end: a job fails without cookies, rotates browsers and remembers the one that worked."""
import sys
import textwrap

import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import QCoreApplication, QEventLoop, QTimer  # noqa: E402

from ytdnld import jobs, ytdlp  # noqa: E402
from ytdnld.config import Settings  # noqa: E402
from ytdnld.project import Project  # noqa: E402

FAKE = textwrap.dedent("""
    import sys
    args = sys.argv[1:]
    b = args[args.index("--cookies-from-browser") + 1] if "--cookies-from-browser" in args else None
    if b is None:
        print("ERROR: [youtube] abc: Sign in to confirm you're not a bot", file=sys.stderr); sys.exit(1)
    if b == "chrome":
        print("ERROR: Could not copy Chrome cookie database", file=sys.stderr); sys.exit(1)
    print("[dl] 100.0%|1MiB/s|00:00|ok"); print("ok with", b)
""")


@pytest.fixture(scope="module")
def app():
    return QCoreApplication.instance() or QCoreApplication([])


def run(job, app):
    loop = QEventLoop()
    job.finished.connect(lambda *_: loop.quit())
    QTimer.singleShot(20000, loop.quit)
    job.start()
    loop.exec()


def make_job(tmp_path, monkeypatch, pref=""):
    fake = tmp_path / "fake_ytdlp.py"
    fake.write_text(FAKE, encoding="utf-8")
    monkeypatch.setattr(ytdlp, "detect_browsers", lambda order: ["chrome", "firefox", "edge"])
    s = Settings()
    s._path = tmp_path / "s.json"
    p = Project(folder=str(tmp_path), name="t", cookies_browser=pref)
    job = jobs.Job(s, p, "test")
    job.steps.append(jobs.Step(lambda b: (sys.executable, [str(fake), "x", *ytdlp.cookie_args(b)])))
    return job, p


def test_fallback_rotates_and_remembers(tmp_path, monkeypatch, app):
    job, p = make_job(tmp_path, monkeypatch)
    run(job, app)
    assert job.state == jobs.DONE, "\n".join(job.log)
    assert job.browser == "firefox"
    assert p.cookies_browser == "firefox"
    assert Project.load(tmp_path).cookies_browser == "firefox"
    assert any("chrome" in l for l in job.log)


def test_never_cookies(tmp_path, monkeypatch, app):
    job, p = make_job(tmp_path, monkeypatch, pref="none")
    run(job, app)
    assert job.state == jobs.FAILED and job.browser is None
