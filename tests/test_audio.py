"""Audio: download arguments, conversion of files on disk, project options."""
import json
import shutil
import subprocess

import pytest

from ytdnld import audio as au
from ytdnld import ytdlp
from ytdnld.catalog import DOWNLOADED, NEW, Catalog
from ytdnld.project import PROJECT_FILE, Project, Source

PL = "https://www.youtube.com/playlist?list=PL1234567890"
CH = "https://www.youtube.com/@abc/videos"


def test_download_args_audio(tmp_path):
    p = Project(folder=str(tmp_path), sources=[Source(CH), Source(PL)], media="audio")
    a = ytdlp.download_args(p, p.sources[0], tmp_path / "d.tsv")
    assert a[a.index("-f") + 1].startswith("ba[acodec^=mp4a]")  # native AAC, no re-encoding
    assert a[a.index("-P") + 1] == str(tmp_path / "Audio")
    assert not any("meta_track" in x for x in a)
    assert any("meta_track" in x for x in ytdlp.download_args(p, p.sources[1], tmp_path / "d.tsv"))
    # a video project, this download as audio; "both" downloads the video
    p.media = "both"
    assert "-x" not in ytdlp.download_args(p, p.sources[0], tmp_path / "d.tsv")
    a = ytdlp.download_args(p, p.sources[0], tmp_path / "d.tsv", audio="opus")
    assert a[a.index("--audio-format") + 1] == "opus"


def test_old_project_file(tmp_path):
    (tmp_path / PROJECT_FILE).write_text(json.dumps({"name": "x", "audio_only": "mp3", "video_dir": ""}))
    p = Project.load(tmp_path)
    assert (p.media, p.audio_format, p.audio_dir) == ("audio", "mp3", "")
    (tmp_path / PROJECT_FILE).write_text(json.dumps({"name": "x", "audio_only": "", "video_dir": ""}))
    assert Project.load(tmp_path).media == "video"


def test_plan(tmp_path):
    p = Project(folder=str(tmp_path), video_dir="videos")
    d = tmp_path / "videos" / "Ch"
    d.mkdir(parents=True)
    names = {i * 11: d / f"v1.5 {i} [{i * 11}].mp4" for i in "abc"}
    for f in names.values():
        f.write_bytes(b"x")
    cat = Catalog.for_project(p)
    for vid, f in names.items():
        cat.mark_downloaded(vid, "T " + vid[0], "20250101", str(f))
    cat.entries["b" * 11].file = "Z:/other computer/x.mp4"  # found by the ID in the file name
    cat.mark_downloaded("d" * 11, "deleted")
    cat.set_info("e" * 11, "new one")
    assert cat.entries["e" * 11].status == NEW
    ready = tmp_path / "Audio" / "Ch" / f"v1.5 c [{'c' * 11}].mp3"
    ready.parent.mkdir(parents=True)
    ready.write_bytes(b"x")
    todo, have, missing = au.plan(p, cat, "mp3")
    assert [i.entry.id[0] for i in todo] == ["a", "b"] and (have, missing) == (1, 1)
    assert todo[0].dst == tmp_path / "Audio" / "Ch" / f"v1.5 a [{'a' * 11}].mp3"
    assert len(au.plan(p, cat, "mp3", ["b" * 11])[0]) == 1


def test_tags(tmp_path):
    cat = Catalog(tmp_path / "v.csv")
    p = Project(folder=str(tmp_path))
    e = cat.set_info("a" * 11, "Lesson", "", "Course", PL, "7")
    assert au.tags_for(e, au.Info(tags={"artist": "Ch"}), tmp_path / "x.mp4", p) == {
        "title": "Lesson", "artist": "Ch", "album": "Course", "track": "7"}
    e = cat.set_info("b" * 11, "Talk", "", "Ch - Videos", CH, "3")
    assert au.tags_for(e, au.Info(), tmp_path / "x.mp4", p) == {"title": "Talk", "artist": "Ch", "album": "Ch"}


@pytest.fixture
def qapp(monkeypatch):
    pytest.importorskip("PySide6")
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.mark.skipif(not au.tools_available(), reason="ffmpeg not installed")
def test_convert_job(tmp_path, qapp):
    from PySide6.QtCore import QEventLoop, QTimer
    from ytdnld.config import Settings
    from ytdnld.jobs import DONE, FAILED, ConvertJob

    p = Project(folder=str(tmp_path))
    good, bad = tmp_path / f"Видео 1 [{'a' * 11}].mp4", tmp_path / f"bad [{'b' * 11}].mp4"
    subprocess.run([shutil.which("ffmpeg"), "-v", "error", "-f", "lavfi", "-i", "testsrc=d=2:s=64x64", "-f", "lavfi",
                    "-i", "sine=d=2", "-c:a", "aac", "-shortest", str(good)], check=True)
    bad.write_bytes(b"not a video")
    before = good.read_bytes()
    cat = Catalog.for_project(p)
    cat.mark_downloaded("a" * 11, "Видео 1", "20250101", str(good))
    cat.mark_downloaded("b" * 11, "bad", "20250101", str(bad))
    cat.save()

    def run(fmt, ids=None):
        job = ConvertJob(Settings(), p, fmt, ids)
        loop = QEventLoop()
        job.finished.connect(lambda _j: loop.quit())
        QTimer.singleShot(30000, loop.quit)
        QTimer.singleShot(0, job.start)
        loop.exec()
        return job

    for fmt, codec in (("m4a", "aac"), ("mp3", "mp3"), ("opus", "opus")):
        job = run(fmt, ["a" * 11])
        out = tmp_path / "Audio" / f"Видео 1 [{'a' * 11}].{fmt}"
        assert job.state == DONE and out.is_file(), "\n".join(job.log)
        info = au.probe(out)
        assert info.codec == codec and info.duration > 1.5 and info.tags["title"] == "Видео 1"
        assert Catalog.for_project(p).entries["a" * 11].audio == str(out)
    job = run("mp3")  # the good one is ready, the broken one fails and leaves nothing behind
    assert job.state == FAILED and not job.converted
    assert len(list((tmp_path / "Audio").iterdir())) == 3
    assert good.read_bytes() == before


def test_check_dialog_as_audio(tmp_path, qapp):
    from types import SimpleNamespace
    from ytdnld.ui.check_dialog import CheckDialog
    vids = [{"id": c * 11, "title": c} for c in "ab"]
    p = Project(folder=str(tmp_path / "1"), name="1", sources=[Source(CH)])
    s = Project(folder=str(tmp_path / "2"), name="2", sources=[Source(CH)], mode="script", script_windows="u.ps1",
                script_linux="u.sh")
    checks = [SimpleNamespace(project=x, new={CH: vids}, new_count=2, error="") for x in (p, s)]
    dlg = CheckDialog(checks, [s])
    dlg._download_audio()
    assert dlg.as_audio and dlg.plan == [(p, {CH: []})]  # scripts are never run for "as audio"


def test_project_dialog(tmp_path, qapp):
    from ytdnld.config import Settings
    from ytdnld.ui.project_dialog import ProjectDialog
    p = Project(folder=str(tmp_path), name="x", sources=[Source(CH)], media="both", audio_format="opus")
    dlg = ProjectDialog(Settings(), p)
    assert dlg.audio_format.isEnabled() and dlg.quality.isEnabled()
    dlg.media.setCurrentIndex(dlg.media.findData("audio"))
    assert not dlg.quality.isEnabled()
    dlg._accept()
    assert (p.media, p.audio_format, p.audio_dir) == ("audio", "opus", "Audio")
