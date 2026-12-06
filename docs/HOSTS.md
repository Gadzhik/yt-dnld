# Supported hosts

yt-dnld detects the host from the URL and picks how to list and download videos.

| Host | Source kinds | How new videos are found | How videos are downloaded |
|---|---|---|---|
| YouTube | channel, playlist, video | `yt-dlp --flat-playlist` | yt-dlp |
| Boosty | blog, blog filtered by tags | Boosty API (built-in lister) | yt-dlp, post by post |
| VK, VK Video, Rutube, Vimeo, Twitch, Dzen, OK, Dailymotion, TikTok, Bilibili, Kick, Rumble, Odysee, PeerTube, … | whatever yt-dlp supports | `yt-dlp --flat-playlist` | yt-dlp |
| Any other site supported by yt-dlp | site | `yt-dlp --flat-playlist` | yt-dlp |

A line that is not a URL is marked *not a URL?* and ignored.

## YouTube

- **Channel:** `https://www.youtube.com/@handle` (or `/channel/UC…`, `/c/name`). The `/videos` tab is used,
  so Shorts and live streams are not mixed in. Add `/shorts` or `/streams` URLs as separate sources if
  you want them.
- **Playlist:** `https://www.youtube.com/playlist?list=PL…`. Files are numbered by playlist position.
- **Single video:** `https://www.youtube.com/watch?v=…` or `https://youtu.be/…`.

Archive lines look like `youtube dQw4w9WgXcQ`.

## Boosty

URL forms:

```
https://boosty.to/<blog>                       all video posts of the blog
https://boosty.to/<blog>?postsTagsIds=1,2      only posts with these tags (e.g. one course)
```

Copy the tag-filtered URL from the browser after clicking a tag on the blog page.

How it works:

1. The built-in lister (`python -m ytdnld.boosty list <URL>`) pages through
   `api.boosty.to/v1/blog/<blog>/post/` and prints every video in the posts (one post may contain several
   videos). The ID of each video matches what yt-dlp writes to the archive (`boosty <video id>`).
2. New videos are downloaded by yt-dlp from their post URLs.

Paid posts need you to be signed in: the lister reads the Boosty `auth` cookie from your browser (via the
yt-dlp Python package listed in `requirements.txt`) and yt-dlp downloads with `--cookies-from-browser`.
The cookie fallback works the same as for YouTube.

Imported Boosty projects with one sub-folder per course keep one source per course, each with its own tags,
archive and folder.

## Other sites

Everything yt-dlp can list works as a channel/playlist source. Some sites need sign-in — use the *Cookies*
option of the project (*Always from browser X*) or rely on the automatic fallback. If a site cannot list
its videos, a project with only such URLs can still download through its own script.

## Adding a host name

Host names shown in the UI come from `KNOWN_HOSTS` in `ytdnld/project.py`; unknown sites show their domain.
Adding a name there is purely cosmetic — downloading works for every site yt-dlp supports.
