# Architecture

yt-dnld is a Python 3.11+ / PySide6 application. yt-dlp and ffmpeg are external programs found on `PATH`;
they are run through `QProcess`, so the UI never blocks and jobs can be cancelled on both Windows and Linux.

## Code layout

```
ytdnld/
  __main__.py          entry point: language, icon, single-instance lock, main window
  config.py            Settings (settings.json), config_dir(), OS detection
  i18n.py              tr(), set_language(); English strings are the keys
  lang_ru.py           Russian translation table
  platform_info.py     OS / Linux distribution detection, install and update commands per distribution
  schedule.py          when automatic checks are due, download time windows
  notify.py            ntfy and Telegram notifications
  autostart.py         start at login (Windows Startup shortcut, XDG autostart)
  project.py           Project and Source models, .yt-dnld.json, host/kind detection, templates
  ytdlp.py             yt-dlp command lines, format selector, progress/list parsing, error classes, browsers
  boosty.py            Boosty API lister (python -m ytdnld.boosty list URL)
  archive.py           reading yt-dlp download-archive files
  audio.py             audio from files on disk: what to convert, tags, ffmpeg command
  catalog.py           video log (videos.csv) and statuses
  importer.py          detection of existing projects in folders
  jobs.py              Job, CheckJob, DownloadJob, ConvertJob, ScriptJob, UpdateYtdlpJob, JobQueue
  resources/           icon.svg (source), icon.png, icon.ico
  ui/
    main_window.py     projects, jobs and log
    project_dialog.py  new/edit project
    import_dialog.py   import of downloaded folders
    check_dialog.py    results of a check
    catalog_dialog.py  video log viewer
    settings_dialog.py global settings
    common.py          helpers: open folders/URLs, app icon, quality lists
tests/                 pytest suite
tools/
  make_icons.py        renders icon.svg to icon.png and a multi-size icon.ico
  list_strings.py      lists tr() strings; --missing ru shows untranslated ones
  make_screenshots.py  renders docs/screenshots from made-up demo projects
  test_linux_docker.sh runs install-linux.sh + a GUI start on Xvfb + the tests in Docker for several distributions
  build_windows.ps1    builds dist/yt-dnld-<version>-windows-x64.zip (PyInstaller)
  build_appimage.sh    builds dist/yt-dnld-<version>-x86_64.AppImage in Docker (Ubuntu 22.04 base);
                       --local: on this machine without Docker (needs this glibc or newer to run)
packaging/
  yt-dnld.spec         PyInstaller spec shared by both builds; launcher.py is its entry point
  aur/PKGBUILD         Arch / AUR package (installs from the release tarball)
.github/workflows/     tests.yml (every push), build.yml (both builds: manual run or v* tag)
docs/                  this documentation
```

## Jobs

A `Job` is a sequence of `Step`s (one process each). `JobQueue` runs jobs in three lanes: checks (up to 3 at
once), downloads/scripts (`max_parallel`) and audio conversion (one at a time). Each job streams its output line by line; `DownloadJob`
parses `--progress-template` lines for percentage, speed and ETA and `--print-to-file after_move` lines for
finished files, which go straight into the video log.

**Cookie fallback.** After a failed step the job classifies `ERROR:` lines: access errors (sign-in, bot
check, 403/429, age, members-only) and cookie-read errors. It then reruns the step with
`--cookies-from-browser` for the next detected browser and stores the working browser in the project.

**Check.** `CheckJob` lists every source (`--flat-playlist --print` with id, title, date, playlist,
index, URL; Boosty via `ytdnld.boosty`), merges the result into the video log and computes new IDs against
all archives of the project.

**Download.** `DownloadJob` downloads either the whole source with the archive, or selected videos (by
playlist index with `-I` plus an ID filter, or by URL batch file when the template has no playlist fields).
Boosty downloads list the blog first and then download the new posts.

**Convert.** `ConvertJob` runs one ffmpeg step per file. It copies the audio track when the codec already fits, writes
to a temporary name and renames it when finished. With `media = "both"` the main window queues it for the videos a
`DownloadJob` has just downloaded.

## Translations

UI strings are written in English and wrapped in `tr("…", **placeholders)`. `lang_<code>.py` maps each
English string to its translation. To add a language:

1. Copy `ytdnld/lang_ru.py` to `ytdnld/lang_<code>.py` and translate the values.
2. Add the code to `LANGUAGES` in `ytdnld/i18n.py`.
3. Run `python tools/list_strings.py --missing <code>` — it must print nothing.

`tests/test_i18n.py` fails if any `tr()` string lacks a Russian translation or a placeholder differs.

## Icon

`ytdnld/resources/icon.svg` is the source. After editing it run `python tools/make_icons.py` to regenerate
`icon.png` (Linux `.desktop`, README) and `icon.ico` (Windows shortcuts). On Windows yt-dnld sets its own
AppUserModelID so the taskbar shows the yt-dnld icon instead of Python's.

## Tests

```bash
python -m pytest
```

The suite covers URL/kind detection, yt-dlp argument building and parsing, the format selector, the video
log, the importer on synthetic folders shaped like real projects (including nested scripts and Boosty
courses), the cookie fallback end to end with a fake yt-dlp, and translation completeness.
