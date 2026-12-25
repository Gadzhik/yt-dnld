from pathlib import Path

from ytdnld import ytdlp
from ytdnld.catalog import DOWNLOADED, NEW, Catalog
from ytdnld.project import PLAYLIST_TEMPLATE, Project, Source, normalize_url, source_kind


def test_normalize_and_kind():
    assert normalize_url("https://www.youtube.com/@examplechannel") == "https://www.youtube.com/@examplechannel/videos"
    assert normalize_url("https://www.youtube.com/@x/streams") == "https://www.youtube.com/@x/streams"
    assert normalize_url("https://www.youtube.com/watch?v=abcdefghijk&list=PL1234567890ab") == \
        "https://www.youtube.com/playlist?list=PL1234567890ab"
    assert source_kind("https://youtu.be/abcdefghijk") == "video"
    assert source_kind("https://boosty.to/x") == "boosty"
    assert source_kind("https://rutube.ru/channel/123/") == "site"
    assert source_kind("не ссылка") == "other"
    assert source_kind("https://www.youtube.com/playlist?list=PL1") == "playlist"


def test_parse_progress_and_list():
    p = ytdlp.parse_progress("[dl] 45.3%|1.2MiB/s|00:10|Название")
    assert p["percent"] == 45.3 and p["title"] == "Название"
    assert ytdlp.parse_progress("[download]  12.0% of 10MiB")["percent"] == 12.0
    assert ytdlp.parse_progress("[info] something") is None
    it = ytdlp.parse_list_line("abcdefghijk\tМоё видео\tNA\tUploads\t3")
    assert it == {"id": "abcdefghijk", "title": "Моё видео", "upload_date": "", "playlist": "Uploads", "index": "3",
                  "url": ""}
    it = ytdlp.parse_list_line("bbbbbbbb-0000-4000-8000-000000000003\tПост\t20261203\tblog\t1\thttps://boosty.to/b/posts/1")
    assert it["url"] == "https://boosty.to/b/posts/1"
    assert ytdlp.parse_list_line("WARNING: x") is None


def test_format_selector():
    # never below 720: first [720..preferred], then higher, else the best available (480)
    assert ytdlp.format_selector(1080, 720) == "bv*[height>=720]+ba/b[height>=720]/bv*+ba/b"
    assert ytdlp.format_selector(480, 720) == "bv*[height>=480]+ba/b[height>=480]/bv*+ba/b"
    assert ytdlp.format_selector(1080, 0) == "bv*+ba/b"


def test_classify_errors():
    assert ytdlp.classify_errors("ERROR: [youtube] x: Sign in to confirm you're not a bot") == "auth"
    assert ytdlp.classify_errors("ERROR: unable to download: HTTP Error 429: Too Many Requests") == "auth"
    assert ytdlp.classify_errors("ERROR: Could not copy Chrome cookie database. See ...") == "cookie_fail"
    assert ytdlp.classify_errors("ERROR: Failed to decrypt with DPAPI") == "cookie_fail"
    # warnings are not access errors
    assert ytdlp.classify_errors("WARNING: Use --cookies-from-browser for more formats") is None
    assert ytdlp.classify_errors("ERROR: Video unavailable") is None


def test_download_args(tmp_path):
    p = Project(folder=str(tmp_path), sources=[Source("https://www.youtube.com/playlist?list=PLabcdefghij")])
    src = p.sources[0]
    a = ytdlp.download_args(p, src, tmp_path / "d.tsv", "firefox")
    assert a[a.index("--cookies-from-browser") + 1] == "firefox"
    assert a[a.index("-o") + 1] == PLAYLIST_TEMPLATE
    assert a[-1] == src.url
    a = ytdlp.download_args(p, src, tmp_path / "d.tsv", None,
                            only=[{"id": "aaaaaaaaaaa", "index": "4"}, {"id": "bbbbbbbbbbb", "index": "9"}])
    assert "--cookies-from-browser" not in a
    assert a[a.index("-I") + 1] == "4,9"
    assert a.count("--match-filters") == 2
    a = ytdlp.download_args(p, src, tmp_path / "d.tsv", None, exclude=["x1", "x2"])
    assert a[a.index("--match-filters") + 1] == "id!=x1 & id!=x2"
    # no playlist fields in the template: download by direct URLs
    p.output_template = "%(title)s [%(id)s].%(ext)s"
    bf = tmp_path / "b.txt"
    a = ytdlp.download_args(p, src, tmp_path / "d.tsv", None, only=[{"id": "aaaaaaaaaaa", "index": "4"}], batch_file=bf)
    assert "-a" in a and "aaaaaaaaaaa" in bf.read_text()


def test_catalog_keeps_titles(tmp_path):
    cat = Catalog(tmp_path / "videos.csv")
    items = [{"id": "a" * 11, "title": "Старое", "upload_date": "20250101"},
             {"id": "b" * 11, "title": "Новое видео", "upload_date": ""}]
    new = cat.apply_listing(items, {"a" * 11}, "src")
    assert [e.id for e in new] == ["b" * 11]
    cat.save()
    cat2 = Catalog(tmp_path / "videos.csv")
    assert cat2.entries["b" * 11].title == "Новое видео"
    assert cat2.entries["b" * 11].status == NEW
    done = tmp_path / "done.tsv"
    done.write_text("b" * 11 + "\tНовое видео\t20260101\tC:/v/x.mp4\n", encoding="utf-8")
    assert cat2.import_done_file(done) == ["b" * 11]
    e = cat2.entries["b" * 11]
    assert e.status == DOWNLOADED and e.upload_date == "20260101" and e.file == "C:/v/x.mp4"
    # a later check with an empty title keeps the known one
    cat2.apply_listing([{"id": "b" * 11, "title": "NA"}], {"b" * 11})
    assert cat2.entries["b" * 11].title == "Новое видео"


def test_project_roundtrip(tmp_path):
    p = Project(folder=str(tmp_path), name="X", sources=[Source("https://www.youtube.com/@x/videos", "a.txt")])
    p.save()
    q = Project.load(tmp_path)
    assert q.name == "X" and q.sources[0].archive == "a.txt" and q.folder == str(tmp_path)
    assert q.archive_for(q.sources[0]) == Path(tmp_path) / "a.txt"
