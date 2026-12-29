# Troubleshooting

## Linux: the window does not open

Run `./yt-dnld.sh` in a terminal to see the error.

- *Python 3.11 or newer is required* — Ubuntu 22.04, Debian 11 and openSUSE Leap ship an older Python.
  Install a newer one (e.g. `python3.11`) and run `./install-linux.sh` again; it picks the newest Python.
- *Could not load the Qt platform plugin "xcb"* — Qt libraries are missing. Run `./install-linux.sh`; it
  installs them for Debian/Ubuntu, Fedora and openSUSE.
- *yt-dlp not found* after installing — `~/.local/bin` is not on your `PATH`. `yt-dnld.sh` adds it for the
  app; for the terminal log out and back in.

## Nothing happens when I start yt-dnld

- Windows: run `yt-dnld.cmd` from a terminal to see messages. Python 3.11+ must be on `PATH`
  (`winget install Python.Python.3.13`).
- Linux: run `./yt-dnld.sh` in a terminal.
- If yt-dnld is already running, a second start only shows *“yt-dnld is already running”* — switch to the
  open window. After a crash the stale lock is cleared automatically.

## “Could not start yt-dlp” although it is installed

The program that started yt-dnld passed on an incomplete `PATH`. On Windows, Explorer itself can lose the user part of
`PATH` while it is running, and then everything started by a double click is affected. Since 0.3.2 yt-dnld restores
the missing folders by itself and also looks in the winget folders (Windows) and `~/.local/bin` (Linux). In older
versions sign out of Windows and back in. If it still is not found, set the full path in *Settings → yt-dlp command*.

## Sign-in and cookies

Messages like *“Sign in to confirm you're not a bot”*, HTTP 403, age restriction or members-only videos
mean the site wants a signed-in user. With **Retry with browser cookies** enabled (default) the job retries
with `--cookies-from-browser` for each installed browser in the configured order and remembers the one
that worked (shown in the job status and log).

- Be signed in to the site in that browser.
- On Windows, Chrome and Edge lock and encrypt their cookie database while running. Close them before
  downloading, or use **Firefox**, which works reliably.
- To force one browser, set *Cookies → Always from browser X* in the project; to disable cookies for a
  project, choose *Never use cookies*.
- *“Could not read cookies from any browser”* — close the browsers or sign in with Firefox.

## “Private video” / “Video unavailable”

The owner made the video private or removed it. Nothing is wrong with the project: the other videos are downloaded and
these get the status *unavailable* in the video log. If the owner gave your account access, sign in to the site in your
browser, choose **Report as new again** in the video log and download again.

## HTTP 429 / “rate-limited”

The site throttles you. The project status shows *rate-limited (HTTP 429), try again later*. Wait an hour or
so; using cookies of a signed-in browser also helps. Lower *Parallel downloads* if it happens often.

## ffmpeg not found

The status bar shows *ffmpeg: NOT FOUND*. Without ffmpeg yt-dlp cannot merge separate video and audio
streams, embed subtitles/thumbnails or make audio files.

- Windows: `winget install yt-dlp.FFmpeg`, then restart yt-dnld.
- Linux: run `./install-linux.sh` again — it installs ffmpeg for your distribution
  (Arch: `ffmpeg`, Debian/Ubuntu: `ffmpeg`, Fedora: `ffmpeg-free` or RPM Fusion `ffmpeg`, openSUSE: `ffmpeg`).

## Audio

- *I switched a project to audio and nothing is downloaded* — its videos are already in the archive. Right-click the
  project → **Convert to audio…** makes the audio from the files on disk.
- *“Video files not found on disk”* in the job log — the videos were deleted, or renamed so that the name no longer
  contains `[id]`. Only files on disk can be converted. To download the sound instead, create a separate project
  with the same URL and *Audio only*.
- *m4a files made by 0.2.x sound poor* — those versions re-encoded the sound at a low bitrate. Since 0.3.0 the original
  AAC track is saved. To replace old files, download them again in a new project.
- *A player does not open opus files* — choose mp3 or m4a.

## Updating yt-dlp fails

- winget reports *“Portable package has been modified”* — this happens when yt-dlp updated itself (e.g.
  `yt-dlp --update-to nightly`). yt-dnld first runs `yt-dlp -U` and only then `winget upgrade --force`, which
  handles it.
- Linux: yt-dlp installed by `install-linux.sh` into `~/.local/bin` updates itself with the button. If yt-dlp
  is a distribution package, yt-dnld shows the command for your distribution: `sudo pacman -Syu yt-dlp`
  (Arch), `sudo dnf upgrade yt-dlp` (Fedora), `sudo zypper update yt-dlp` (openSUSE). The Debian/Ubuntu
  package is usually too old for YouTube: remove it (`sudo apt remove yt-dlp`) and run `./install-linux.sh`.

## Old videos are reported as new after import

The archive file was not found or belongs to another source. Open **Edit… → Advanced** and set the right
*Archive file*, or add it per URL as `URL | archive file`. Alternatively mark the videos as *skipped* in the
check dialog.

## A project shows “cannot be checked”

No URLs were found for it. Add the channel/playlist URL in **Edit…** — or let the project script download,
in which case yt-dnld simply runs the script.

## Projects disappeared from the list

The list lives in `settings.json` (see [Configuration](CONFIGURATION.md)). If a project folder was moved
or its drive is not connected, the status bar shows *Project folders not found*; reconnect the drive or
import the folder from its new place — its `.yt-dnld.json` is reused.

## Where are the logs?

Every job keeps its full yt-dlp output; select the job in the Jobs table. Errors from yt-dlp start with
`ERROR:`.
