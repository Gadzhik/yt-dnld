# Configuration and files

## Global settings

| OS | File |
|---|---|
| Windows | `%APPDATA%\yt-dnld\settings.json` |
| Linux | `~/.config/yt-dnld/settings.json` (or `$XDG_CONFIG_HOME/yt-dnld/`) |

The file is written atomically (temporary file + rename), so a crash never leaves it half-written. The
same folder holds `yt-dnld.lock`, which prevents a second instance from starting.

| Key | Default | Meaning |
|---|---|---|
| `projects` | `[]` | Folders of registered projects |
| `language` | `"en"` | UI language: `en` or `ru` |
| `max_parallel` | `2` | Simultaneous download jobs (checks: up to 3) |
| `cookies_fallback` | `true` | Retry with browser cookies on access errors |
| `cookie_browsers` | `firefox, chrome, chromium, edge, brave, vivaldi, opera` | Browser order for the fallback |
| `default_quality` | `1080` | Preferred max height for new projects (`0` = best) |
| `default_min_quality` | `720` | Minimum height for new projects (`0` = no minimum) |
| `default_subs` | `"en,ru"` | Subtitle languages for new projects |
| `ytdlp_path` | `"yt-dlp"` | yt-dlp executable |
| `window_geometry` | | Saved window position and size |

Everything is editable in **Settings**; editing the file by hand while yt-dnld is closed is fine too.

## Project file: `<project>/.yt-dnld.json`

Stored inside the project folder, with paths relative to it, so a project folder can be copied to another
computer and imported there.

| Key | Meaning |
|---|---|
| `name` | Display name |
| `sources` | List of `{url, archive, video_dir}`; empty `archive`/`video_dir` = project defaults |
| `mode` | `builtin` (yt-dnld downloads) or `script` |
| `script_windows`, `script_linux` | Update scripts for script mode |
| `archive` | Default archive file (`archive.txt`) |
| `extra_archives` | More archive files whose IDs count as downloaded |
| `video_dir` | Base folder for videos (empty for new projects) |
| `output_template` | yt-dlp output template; empty = automatic |
| `quality`, `min_quality` | Max and min video height |
| `container` | `mp4` or `mkv` |
| `subs_langs`, `embed_subs`, `embed_thumbnail` | Subtitles and embedding |
| `cookies_browser` | `""` auto, `"none"`, or a browser name; set automatically when a browser worked |
| `extra_args` | Additional yt-dlp arguments |
| `last_check` | Time of the last check |
| `note` | Free text |

## Video log: `<project>/.yt-dnld/videos.csv`

UTF-8 CSV, one row per video:

| Column | Meaning |
|---|---|
| `id` | Video ID (the same as in the archive) |
| `title` | Title (kept even if the video is deleted from the site) |
| `upload_date` | `YYYYMMDD` |
| `playlist` | Playlist or channel title |
| `status` | `new`, `downloaded`, `skipped`, `failed` |
| `file` | Path of the downloaded file |
| `found_at` | When yt-dnld first saw the video |
| `source` | Source URL the video came from |
| `index` | Position in the playlist |
| `url` | Video page URL |

The file opens in any spreadsheet program. A later check never erases a known title with an empty one.

## Archive files

Plain yt-dlp `--download-archive` files: one `<extractor> <id>` per line (`youtube dQw4w9WgXcQ`,
`boosty 0b1c…`). yt-dnld reads every archive of a project to decide what is new and passes the source's
archive to yt-dlp so that nothing is downloaded twice. To re-download a video, delete its line from the
archive.

## File name templates

When the template is empty yt-dnld chooses one by source kind:

| Source | Template | Example |
|---|---|---|
| Channel, single video, other sites | `%(channel,uploader,playlist_uploader\|Videos)s/%(upload_date>%Y-%m-%d)s - %(title)s [%(id)s].%(ext)s` | `Some Channel/2026-11-30 - Title [dQw4w9WgXcQ].mp4` |
| Playlist | `%(playlist_title,playlist\|Playlist)s/%(playlist_index)03d - %(title)s [%(id)s].%(ext)s` | `Course/003 - Title [abc].mp4` |

The template is relative to the video folder (or the project folder). Keep `[%(id)s]` in custom templates:
the importer and the video log use it to match files to videos. See the
[yt-dlp output template docs](https://github.com/yt-dlp/yt-dlp#output-template) for all fields.

## Quality selection

For preferred quality `Q` and minimum `M` yt-dnld passes

```
-f "bv*[height>=M]+ba/b[height>=M]/bv*+ba/b"  -S "res:Q,vcodec:h264,acodec:m4a"
```

which means: the best format not above `Q`, preferring H.264/AAC; never below `M` if such a format exists;
higher than `Q` if nothing between `M` and `Q` exists; otherwise the best available.

## yt-dlp defaults

Every run uses `--retries 20 --fragment-retries 20 --sleep-requests 1`; downloads add
`--continue --no-overwrites --windows-filenames --concurrent-fragments 4 --sleep-interval 3
--max-sleep-interval 8 --embed-metadata --embed-chapters`. Add anything else in the project's
*Extra arguments*.
