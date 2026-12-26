# yt-dnld user guide

- [Main window](#main-window)
- [New project](#new-project)
- [Import downloaded projects](#import-downloaded-projects)
- [Checking for new videos](#checking-for-new-videos)
- [Downloading](#downloading)
- [Video log](#video-log)
- [Project menu](#project-menu)
- [Tray and automatic checks](#tray-and-automatic-checks)
- [Notifications](#notifications)
- [Settings](#settings)
- [Updating yt-dlp](#updating-yt-dlp)
- [Keyboard shortcuts](#keyboard-shortcuts)

## Main window

The window has three parts, separated by draggable splitters.

**Toolbar**

| Button | What it does |
|---|---|
| ➕ New project (Ctrl+N) | Create a project from one or more URLs |
| 📂 Import downloaded (Ctrl+I) | Add folders downloaded earlier |
| 🔄 Check for new videos (F5) | Check every project and show what is new |
| ⬇ Download new everywhere | Download everything new in every project without the check dialog |
| ⚙ Settings | Language, parallel downloads, cookies, defaults |
| ⟳ Update yt-dlp | Update the yt-dlp program |
| ❔ Help (F1) | Opens this guide |

**Projects table**

| Column | Meaning |
|---|---|
| Project | Project name |
| Downloads by | *yt-dnld* (built-in download) or *script* (the project's own script, shown in brackets) |
| Host / sources | Detected host and source kinds, e.g. `YouTube: playlist ×3`, `Boosty: blog` |
| Downloaded / New | Counts from the video log; *New* is bold green when there is something to download |
| Last check | Time of the last successful check |
| Status | Result of the latest job: *checking…*, *new: 3*, *updated*, *finished with errors*, *rate-limited* |
| Folder | Project folder |

Double-click a project to open its video log; right-click for the [project menu](#project-menu). The
buttons above the table (Check, Download new, Video log, Edit, Open folder) act on the selected projects.

**Jobs table and log.** Every check, download or script run is a job with a progress bar and status.
Select a job to see its live output in the log pane below. *Stop* cancels the selected job, *Stop all*
cancels everything, *Clear finished* removes completed jobs from the list. The status bar shows the yt-dlp
version and whether ffmpeg was found.

## New project

| Field | Description |
|---|---|
| URLs | One URL per line: channel, playlist, single video or Boosty blog. The host is detected automatically. Lines starting with `#` are ignored |
| Download | *Video*, *Audio only* or *Video + audio file*, and the audio format. See [Audio](#audio) |
| Name | Shown in the projects list. Default: the folder name |
| Project folder | Where the project lives |
| A separate project for each URL | Creates one project per URL in sub-folders of the chosen folder (named after the channel/playlist) |
| Start downloading right away | Queue a download as soon as the project is saved |
| Downloading | *Download with yt-dnld* or *Run the project's own script* |
| Windows script / Linux script | Script used in script mode (`.ps1`, `.cmd`, `.bat` / `.sh`), relative to the project folder |

**Download options** (built-in mode only)

| Option | Description |
|---|---|
| Preferred quality (max) | Highest resolution to download (Best, 2160p … 360p) |
| Minimum quality | Never go below this. If missing, the nearest higher quality is used; if the video has nothing at this level or above, the best available |
| Container | `mp4` or `mkv` |
| Subtitles | Comma-separated language codes (`en,ru`); empty for none |
| Embed subtitles / Embed thumbnail | Put subtitles and the thumbnail inside the video file |
| SponsorBlock | YouTube only. *Mark as chapters* adds chapters for sponsor segments; *Cut out* removes paid promotion, self-promotion and “like and subscribe” reminders (needs ffmpeg). Segments come from the [SponsorBlock](https://sponsor.ajay.app) community |
| YouTube channels also: Shorts / Past live streams | Besides the channel's *Videos* tab, also check and download its *Shorts* and/or *Live* tab. They use the channel's archive and folder |
| Cookies | *Auto* (no cookies, browsers on error), *Never*, or *Always from browser X* |

**Advanced** (collapsed by default; mostly for imported projects)

| Option | Description |
|---|---|
| Archive file | yt-dlp `--download-archive` file with the IDs of downloaded videos. Default `archive.txt` |
| Video folder | Base folder for videos inside the project. Leave empty for new projects — yt-dlp already puts videos into a sub-folder named after the channel or playlist. Imported projects keep their folder (e.g. `videos`) |
| Audio folder | Folder for audio files inside the project. Default `Audio`; empty = the project folder itself |
| File name template | yt-dlp output template. Empty = automatic (see [Configuration](CONFIGURATION.md#file-name-templates)) |
| Extra arguments | Any additional yt-dlp arguments |
| Note | Free text |

A URL line may also carry its own archive and video folder: `URL | archive file | video folder`.
That is how imported projects with one archive per playlist are stored.

If the chosen folder already contains a project, the new URLs are added to it.

## Import downloaded projects

Use this for folders downloaded before yt-dnld existed.

- **Add folder…** — scan one folder.
- **Find projects inside a folder…** — scan every sub-folder that looks like a project (contains scripts or
  yt-dlp archive files), e.g. `D:\` with several channels.

The scanner looks up to three levels deep and detects:

- URLs in scripts and text files (`.ps1 .bat .cmd .sh .txt .conf .cfg`), e.g. `playlists.txt`;
- yt-dlp archive files (lines like `youtube dQw4w9WgXcQ`) and which URL they belong to;
- the output template (`-o`), video folder, subtitle languages and cookie browser used by the script;
- the update script; if it contains custom logic (index files, API calls, extra steps), the project is
  imported in *script* mode;
- Boosty blogs, tags and per-course sub-folders;
- an existing `.yt-dnld.json` (a project moved from another computer is restored as is).

Each row shows the detected sources, archives and notes. Double-click a row to fix anything before
importing. Rows already registered in yt-dnld are unticked.

After import the video log is filled from the archive files, from `[VIDEOID]` in file names and from
`index.csv` if present. Press **Check for new videos** afterwards — it also fills in titles of videos that
were known only by ID.

Projects imported without any URL are rescanned automatically at startup; you can also rescan by hand via
**Rescan folder…** in the project menu.

## Checking for new videos

**Check for new videos** (F5) checks all projects; **Check** above the table checks the selected ones.
Up to three checks run at the same time.

For every source yt-dnld lists the videos (`yt-dlp --flat-playlist`, or the Boosty API) and compares the
IDs with the project's archive files and the video log. Titles, dates and URLs of all listed videos are
saved to the video log even if you download nothing.

When all checks finish, the results dialog opens:

- projects are sorted by the number of new videos; projects with several sources show one branch per URL;
- tick or untick videos (ticking a project ticks all its videos);
- **Download checked** — download the ticked videos;
- **Download all new** — download everything new in every listed project;
- **Download checked as audio** — only the sound of the ticked videos, in the project's audio format, whatever
  the project downloads otherwise (projects in *script* mode are left out);
- pressing Enter closes the dialog: downloads start only from the buttons;
- **Skip checked videos** — mark them as *skipped*: they will not be reported as new again
  (undo in the video log);
- projects in *script* mode download through their script; their videos are shown for information;
- projects that cannot be checked (no URLs) are listed at the bottom and ticked if they have a script —
  the script is run.

## Downloading

A download job runs yt-dlp with the project settings, the archive file (so nothing is downloaded twice)
and polite pauses between requests. Progress shows the percentage, speed, ETA and current title. When a
video is finished it is marked *downloaded* in the video log together with its file path.

Private and removed videos do not make a job fail: it ends as *done* with a note such as *unavailable: 2*. Private
ones are tried once more with browser cookies in case you have access. Then the videos get the status *unavailable*
and are neither reported as new nor tried again. To try one again, choose **Report as new again** in the video log.

The number of simultaneous downloads is set in Settings (default 2). Additional jobs wait in the queue.
Stopped or interrupted downloads continue from the partial file next time.

Projects in *script* mode run their script (`powershell -ExecutionPolicy Bypass -File …` on Windows,
`bash …` on Linux) with the project folder as working directory. After the script, yt-dnld re-reads the
archives and updates the video log.

## Audio

Choose what a project downloads at the top of the project dialog:

- **Audio only** — for podcasts, lectures and music; quality and subtitles are ignored;
- **Video + audio file** — the video as usual, then an audio file made from it. Nothing is downloaded twice.

| Format | When to use it |
|---|---|
| m4a (AAC) | Default. YouTube has this sound ready-made, so it is saved without re-encoding |
| opus | Also saved without re-encoding; smaller files, but old players may not open it. Files converted from videos on disk have no cover |
| mp3 | Plays everywhere; always re-encoded |

Audio files go to the `Audio` folder of the project with the same sub-folders and names as the videos. They get
player tags: title, channel (artist), playlist (album) and the position in the playlist (track number).

**Videos you already have** are converted with ffmpeg, without downloading: right-click a project, or selected
videos in the video log, and choose **Convert to audio…**. Files that already exist are skipped and the videos are
never changed. When you switch an existing project to audio, yt-dnld offers to do this: videos in the archive are
not downloaded again.

Good to know:

- A video downloaded as audio counts as downloaded, so it is not reported as new later.
- Projects in *script* mode cannot download audio, but their downloaded videos can be converted.
- If you stop a *Video + audio file* download, audio is not made for the videos that had already finished. Use
  **Convert to audio…** for them.
- Conversion needs ffmpeg and runs one file at a time next to the downloads.

## Video log

Double-click a project (or **Video log**) to see every known video:

- search by title or ID, filter by status (*new*, *downloaded*, *skipped*, *unavailable*, *error*);
- double-click: show the file if downloaded, otherwise open the video page;
- right-click: open the video page, show the video or audio file, **Convert to audio…** (selected videos), **Skip**,
  **Report as new again**.

The log is stored in `<project>/.yt-dnld/videos.csv` and survives deletion of videos from the site.

## Project menu

Right-click a project:

| Item | Description |
|---|---|
| Check for new videos | Check only this project |
| Download new | Download without the check dialog |
| Run the project script | Shown for built-in projects that also have a script |
| Video log… | Open the video log |
| Convert to audio… | Make audio files from the downloaded videos |
| Open folder | Open the folder in the file manager |
| Edit… | Change URLs and options |
| Rescan folder… | Detect URLs, archives and scripts again and review the result |
| Remove from yt-dnld… | Forget the project. Files stay on disk |

## Tray and automatic checks

yt-dnld puts its icon in the system tray (Windows notification area; on Linux the tray of your panel —
GNOME needs the *AppIndicator* extension, Omarchy/Hyprland shows it in Waybar). Closing the window keeps
the app running there; the status bar and the tray tooltip show when the next check runs.

Tray icon: click — show or hide the window; right-click menu — *Show yt-dnld*, *Check for new videos*,
*Download new everywhere*, *Pause automatic checks*, *Settings…*, *Quit*.

**Automatic checks** (Settings → *Automatic*):

| Setting | Description |
|---|---|
| Check for new videos | Off, every hour, 3, 6 (default), 12 hours or once a day. The first check runs about 30 seconds after start if it is due |
| Download new videos automatically | *No — only notify* (default): click the notification to open the usual results dialog. *Yes, right away*. *Yes, but only during the hours below* |
| Download hours | Daily window such as `01:00-07:00` (may cross midnight: `23:00-06:00`). Videos found outside the window are downloaded when it opens |
| Closing the window keeps yt-dnld running in the tray | Otherwise closing quits |
| Start yt-dnld (in the tray) when I log in | Windows: shortcut in the Startup folder. Linux: `~/.config/autostart/yt-dnld.desktop` (GNOME, KDE, Xfce, Hyprland with uwsm; plain Hyprland: add `exec-once = yt-dnld --minimized` to its config) |

With *No — only notify* nothing is downloaded until you choose it. When automatic downloads are on, the status bar says
so. Turning them off also cancels a download that was waiting for its hours; pausing the checks holds it.

Automatic downloads take everything new from each source (by the archive), skip videos marked *skip*, and
run the script of projects in script mode. When they finish, a notification shows how many videos were
downloaded. Starting yt-dnld again while it runs in the tray just shows its window.

## Notifications

Settings → *Notifications*:

- **Desktop notifications** — shown by the tray icon (Linux without a tray: `notify-send`).
- **ntfy** — free push notifications to your phone: install the [ntfy app](https://ntfy.sh), subscribe to a
  topic with a hard-to-guess name and enter its URL, e.g. `https://ntfy.sh/my-videos-k3j9`. Your own ntfy
  server works too.
- **Telegram** — create a bot with @BotFather, send it any message, open
  `https://api.telegram.org/bot<token>/getUpdates` to find the chat ID, enter token and chat ID.

**Send a test notification** checks the configuration. Notifications are sent when an automatic check finds
new videos and when automatic downloads finish (manual checks don't notify — you see the results anyway).

## Settings

Settings has three tabs: *General* (below), [*Automatic*](#tray-and-automatic-checks) and
[*Notifications*](#notifications).

| Setting | Description |
|---|---|
| Language | English or Russian; applied after restart |
| Parallel downloads | 1–8 simultaneous download jobs |
| Retry with browser cookies | Enables the automatic cookie fallback (see [Troubleshooting](TROUBLESHOOTING.md#sign-in-and-cookies)) |
| Browser order | Order in which browsers are tried, e.g. `firefox, chrome, edge` |
| Quality / Minimum quality / Subtitles for new projects | Defaults for the project dialog |
| yt-dlp command | Name or full path of the yt-dlp executable |

## Updating yt-dlp

Sites change often, so keep yt-dlp fresh. **⟳ Update yt-dlp** runs `yt-dlp -U`; for winget installs it
falls back to `winget upgrade --force`. On Linux, when yt-dlp is a distribution package, yt-dnld detects
the distribution and shows the right command (`pacman`, `dnf`, `zypper`; on Debian/Ubuntu it suggests
replacing the outdated package with the official release via `install-linux.sh`).

## Keyboard shortcuts

| Key | Action |
|---|---|
| Ctrl+N | New project |
| Ctrl+I | Import downloaded |
| F5 | Check for new videos |
| F1 | Help |
