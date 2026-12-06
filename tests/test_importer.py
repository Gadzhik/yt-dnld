"""Import on synthetic folders shaped like real projects."""
from ytdnld.importer import fill_catalog, scan

ID1, ID2 = "AAAAAAAAAA1", "BBBBBBBBBB2"


def _w(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_simple_channel_bat(tmp_path):  # channel + .bat script
    _w(tmp_path / "update.bat", '@echo off\nyt-dlp --download-archive "archive.txt" -o '
       '"videos/%%(upload_date>%%Y-%%m-%%d)s - %%(title)s [%%(id)s].%%(ext)s" "https://www.youtube.com/@examplechannel/videos"\n')
    _w(tmp_path / "archive.txt", f"youtube {ID1}\nyoutube {ID2}\n")
    _w(tmp_path / "videos" / f"2026-10-08 - Пример видео [{ID1}].mp4", "")
    r = scan(tmp_path)
    p = r.project
    assert p.mode == "builtin"
    assert [s.url for s in p.sources] == ["https://www.youtube.com/@examplechannel/videos"]
    assert p.archive == "archive.txt" and p.video_dir == "videos"
    assert p.output_template == "%(upload_date>%Y-%m-%d)s - %(title)s [%(id)s].%(ext)s"
    cat = fill_catalog(p)
    assert cat.entries[ID1].title == "Пример видео"
    assert cat.entries[ID2].status == "downloaded"


def test_playlists_with_archive_per_playlist(tmp_path):  # playlists, one archive each
    pl = "PLexample0000000000000000000000001"
    _w(tmp_path / "playlists.txt", f"# Example playlist\nhttps://www.youtube.com/playlist?list={pl}\n")
    _w(tmp_path / "download.ps1", '<#\n.EXAMPLE\n .\\download.ps1 -Url "https://www.youtube.com/playlist?list=XXXX"\n#>\n'
       "yt-dlp --sub-langs en,ru --output '%(playlist_title)s/%(playlist_index)03d - %(title)s [%(id)s].%(ext)s' $pl\n"
       "& python translate_subs.py\n")
    _w(tmp_path / "download.sh", "yt-dlp \"$pl\"\n")
    _w(tmp_path / "archive" / f"{pl}.txt", f"youtube {ID1}\n")
    (tmp_path / "Videos").mkdir()
    p = scan(tmp_path).project
    assert [s.url for s in p.sources] == [f"https://www.youtube.com/playlist?list={pl}"]
    assert p.sources[0].archive == f"archive/{pl}.txt"
    assert p.mode == "script" and p.script_windows == "download.ps1" and p.script_linux == "download.sh"
    assert p.subs_langs == "en,ru"


def test_special_logic_and_vars(tmp_path):  # script with custom logic
    _w(tmp_path / "update.ps1", "$Channel = 'https://www.youtube.com/@samplechannel/videos'\n"
       "$rows = Import-Csv index.csv\n& yt-dlp --sub-langs', 'ru' \"https://www.youtube.com/watch?v=$id\"\n"
       "'--cookies-from-browser', 'firefox'\n")
    _w(tmp_path / "channel-archive.txt", f"youtube {ID1}\n")
    _w(tmp_path / "index.csv", f"num,id,title\n001,{ID1},Stay tuned\n")
    p = scan(tmp_path).project
    assert p.mode == "script"
    assert [s.url for s in p.sources] == ["https://www.youtube.com/@samplechannel/videos"]
    assert p.cookies_browser == "firefox" and p.subs_langs == "ru"
    assert fill_catalog(p).entries[ID1].title == "Stay tuned"


def test_boosty_courses_in_subfolders(tmp_path):  # Boosty courses in sub-folders
    _w(tmp_path / "Update videos.ps1",
       "$courses = [ordered]@{\n    'Java' = '1001,2002'\n    'sql'  = '1001,3003'\n}\n"
       '$api = "https://api.boosty.to/v1/blog/exampleblog/post/?limit=100"\n'
       "$resp = Invoke-RestMethod -Uri $api\nyt-dlp -a urls.txt\n")
    _w(tmp_path / "Java" / "archive.txt", "boosty aaaaaaaa-0000-4000-8000-000000000001\n")
    _w(tmp_path / "sql" / "archive.txt", "boosty aaaaaaaa-0000-4000-8000-000000000002\n")
    _w(tmp_path / "Java" / "urls.txt", "https://boosty.to/exampleblog/posts/11111111-2222-4333-8444-555555555555\n")
    r = scan(tmp_path)
    p = r.project
    assert p.mode == "builtin" and p.can_check
    assert [(s.url, s.archive, s.video_dir) for s in p.sources] == [
        ("https://boosty.to/exampleblog?postsTagsIds=1001,2002", "Java/archive.txt", "Java"),
        ("https://boosty.to/exampleblog?postsTagsIds=1001,3003", "sql/archive.txt", "sql")]


def test_scripts_in_nested_folder(tmp_path):  # script in a sub-folder
    _w(tmp_path / "YouTube" / "download.ps1", "yt-dlp --download-archive a.txt https://www.youtube.com/@x/videos\n")
    p = scan(tmp_path).project
    assert p.script_windows == "YouTube/download.ps1"
    assert [s.url for s in p.sources] == ["https://www.youtube.com/@x/videos"]


def test_rescan_ignores_empty_saved_project(tmp_path):
    from ytdnld.project import Project
    Project(folder=str(tmp_path), name="Моё имя").save()  # empty project left by an old import
    _w(tmp_path / "sub" / "update.bat", "yt-dlp https://www.youtube.com/@x/videos\n")
    p = scan(tmp_path).project
    assert p.name == "Моё имя" and p.sources
