<p align="center"><img src="ytdnld/resources/icon.png" width="96" alt="yt-dnld icon"></p>

# yt-dnld

**One desktop app to download whole channels and playlists and keep them up to date.**

yt-dnld is a graphical front end for [yt-dlp](https://github.com/yt-dlp/yt-dlp). You add a channel or
playlist once; afterwards one button — **Check for new videos** — looks at every project, shows what is new
(with titles), and downloads what you choose. It works with YouTube, Boosty and any other site yt-dlp
supports (VK, Rutube, Vimeo, Twitch, Dzen, … — about 1800 sites). The host is detected from the URL.

Runs on **Windows 10/11** and **Linux** (tested on Omarchy / Arch + Hyprland). Interface languages:
English (default) and Russian.

![Main window](docs/screenshots/main-window.png)

## Screenshots

| Check results | New project |
|---|---|
| ![Check results](docs/screenshots/check-results.png) | ![New project](docs/screenshots/new-project.png) |

| Video log | Settings |
|---|---|
| ![Video log](docs/screenshots/video-log.png) | ![Settings](docs/screenshots/settings.png) |

*Screenshots show made-up demo projects (`python tools/make_screenshots.py`).*

## Features

- **Runs in the tray and checks on its own** every 1–24 hours. A desktop notification (and optionally a push
  to your phone via [ntfy](https://ntfy.sh) or Telegram) tells you what is new. New videos can be downloaded
  automatically — right away or only during the hours you choose (e.g. at night). Optional start at login.
- **Projects.** A project is a folder plus one or more URLs (channels, playlists, Boosty blogs). Several
  playlists can live in one project.
- **Parallel downloads** with a progress bar, a live log and a *Stop* button per job. Stopped downloads
  resume next time.
- **Check for new videos** across all projects at once. The results dialog lists new videos by project with
  titles and dates: download the checked ones, download all, or mark some as *skipped*.
- **Video log** per project: title, date, status and file of every video ever seen — including videos that
  were later deleted from the site.
- **Import** folders you downloaded earlier with your own scripts. yt-dnld finds URLs, yt-dlp archive files,
  the file name template and the update script (also in nested folders) and never re-downloads what you
  already have.
- **Two download modes:** yt-dnld runs yt-dlp itself, or it runs the project's own script (for projects with
  custom logic). New videos are detected by yt-dnld in both modes.
- **Audio:** download only the sound, or the video plus an audio file (m4a, mp3, opus), with player tags and a
  separate `Audio` folder. Videos you already have can be converted without downloading them again.
- **Per-project options:** SponsorBlock (mark or cut out
  sponsor segments), and the Shorts / past live streams tabs of YouTube channels.
- **Quality rules:** preferred maximum (e.g. 1080p) and a minimum (default 720p). If 720p is missing the
  nearest higher quality is used; if a video has nothing at 720p or above, the best available (e.g. 480p).
- **Browser cookies on demand:** when a site asks to sign in (bot check, 403/429, age or members-only), the
  job retries with cookies from your installed browsers and remembers the one that worked.
- **Update yt-dlp** from the toolbar (handles winget installs, including modified portable packages).
- Projects, settings and window size persist between launches; only one instance runs at a time.

## Download

Ready-made builds are on the [Releases page](https://github.com/Gadzhik/yt-dnld/releases):

| System | File | How to run |
|---|---|---|
| Windows 10/11 x64 | `yt-dnld-<version>-windows-x64.zip` | Unzip anywhere and run `yt-dnld\yt-dnld.exe`. Python is not needed |
| Linux x86_64 | `yt-dnld-<version>-x86_64.AppImage` | `chmod +x yt-dnld-*.AppImage && ./yt-dnld-*.AppImage` |
| Arch / Omarchy | [`packaging/aur/PKGBUILD`](packaging/aur/PKGBUILD) | `makepkg -si` in a folder with the PKGBUILD |

The builds contain the app only: **yt-dlp and ffmpeg must be installed** —
Windows: `winget install yt-dlp.yt-dlp yt-dlp.FFmpeg`; Linux: `./install-linux.sh --deps-only` from the
source tree or your package manager (see below). If the AppImage does not start, run it with
`--appimage-extract-and-run` (systems without FUSE).

To build yourself: `tools\build_windows.ps1` (Windows) and `tools/build_appimage.sh` (Linux, needs Docker), or run the
*build* workflow on GitHub Actions. `tools/build_appimage.sh --local` builds without Docker, with your own `python3`
(3.11+); that AppImage runs only on systems with a glibc as new as yours, so use it for yourself, not for releases.

## Quick start (from source)

### Windows

Requirements: Python 3.11+ (`winget install Python.Python.3.13`).

```powershell
powershell -ExecutionPolicy Bypass -File install-windows.ps1
```

The installer gets yt-dlp and ffmpeg via winget, creates the Python environment and adds **yt-dnld**
shortcuts (with the app icon) to the Start menu and the desktop. Without installing you can simply
double-click `yt-dnld.cmd` — it creates `.venv` on the first run.

### Linux (any distribution)

```bash
git clone https://github.com/Gadzhik/yt-dnld.git && cd yt-dnld
./install-linux.sh
./yt-dnld.sh          # or pick “yt-dnld” in the app launcher
```

`install-linux.sh` reads `/etc/os-release`, detects the distribution and installs everything with its
package manager:

| Family | Package manager | What is installed |
|---|---|---|
| Arch, Omarchy, Manjaro, EndeavourOS, CachyOS | pacman | `python yt-dlp ffmpeg pyside6` |
| Debian, Ubuntu, Mint, Pop!_OS, Kali, … | apt | Python + venv, ffmpeg, Qt runtime libraries; yt-dlp from the official release (the apt package is too old for YouTube); `python3.11` if the system Python is older |
| Fedora, RHEL, Rocky, AlmaLinux | dnf | Python, yt-dlp, ffmpeg (RPM Fusion) or `ffmpeg-free`, Qt runtime libraries |
| openSUSE Tumbleweed / Leap | zypper | Python (`python311` on Leap), yt-dlp, ffmpeg, Qt runtime libraries |
| anything else | — | official yt-dlp release; install Python 3.11+ and ffmpeg yourself |

It then creates the Python environment (`.venv` with PySide6) and an app launcher entry with the icon.
`./install-linux.sh --no-deps` skips the system packages. Works on X11 and Wayland.

Checked in Docker with `tools/test_linux_docker.sh` (install, GUI start on X11, test suite):

| Distribution | Result |
|---|---|
| Arch Linux (rolling) | ✅ |
| Ubuntu 24.04 | ✅ |
| Ubuntu 22.04 (Python 3.11 added automatically) | ✅ |
| Debian 12 | ✅ |
| Fedora 45 | ✅ |
| openSUSE Tumbleweed | ✅ |

### First steps

1. **➕ New project** — paste channel/playlist URLs, choose a folder, press OK. Downloading starts at once
   (untick *Start downloading right away* to only add the project).
2. Or **📂 Import downloaded** — add folders you already have; review what was detected; import.
3. Later press **🔄 Check for new videos** (F5) and pick what to download.

## Documentation

| Document | Contents |
|---|---|
| [User guide](docs/USER_GUIDE.md) | Every window and button, step by step |
| [Hosts](docs/HOSTS.md) | YouTube, Boosty and other sites; how new videos are found |
| [Configuration and files](docs/CONFIGURATION.md) | Settings, project file, video log, archive files, templates |
| [Troubleshooting](docs/TROUBLESHOOTING.md) | Cookies, sign-in errors, HTTP 429, ffmpeg, updates |
| [Architecture](docs/ARCHITECTURE.md) | Code layout, job queue, translations, tests |

Want only the sound? Choose *Audio only* or *Video + audio file* in the project dialog — see
[Audio](docs/USER_GUIDE.md#audio).

**F1 / ❔ Help** in the app opens the user guide.

## Where videos go

New projects need no extra folders: videos are saved in a sub-folder named after the channel or playlist.

```
<project folder>/
  <Channel name>/2026-11-30 - Video title [VIDEOID].mp4        # channel URL
  <Playlist title>/003 - Video title [VIDEOID].mp4             # playlist URL
  archive.txt                                                   # yt-dlp download archive
  .yt-dnld.json                                                 # project settings
  .yt-dnld/videos.csv                                           # video log (titles, statuses, files)
```

Imported projects keep their existing layout (e.g. a `videos/` folder and their own file name template):
the *Advanced* section of the project dialog holds the archive file, video folder, template and extra
yt-dlp arguments for that case.

## Running the tests

```bash
.venv\Scripts\python -m pytest     # Windows
.venv/bin/python -m pytest         # Linux
```

## License and credits

yt-dnld is free software under the [MIT License](LICENSE): anyone may use, copy, modify and
distribute it.


yt-dnld drives [yt-dlp](https://github.com/yt-dlp/yt-dlp) and [FFmpeg](https://ffmpeg.org/); the GUI uses
[Qt for Python (PySide6)](https://doc.qt.io/qtforpython/). Download only content you have the right to
download and respect each site's terms of service.
