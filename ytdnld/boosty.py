"""List the videos of a Boosty blog via its public API (yt-dlp can download posts but cannot list a blog).

Runs as a separate process; output has the same format as `yt-dlp --flat-playlist --print`:
    python -m ytdnld.boosty list <url> [--cookies-from-browser BROWSER]

URLs:
    https://boosty.to/<blog>                         — all posts
    https://boosty.to/<blog>?postsTagsIds=1,2        — posts with tags (as in the address bar after filtering)
    https://boosty.to/<blog>/posts/<id>              — a single post
Video ID = ID of the clip inside the post (that is what yt-dlp writes to its archive: "boosty <id>").
"""
from __future__ import annotations

import datetime as dt
import json
import re
import sys
import urllib.parse
import urllib.request

API = "https://api.boosty.to/v1/blog"
VIDEO_TYPES = {"ok_video", "video"}
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) yt-dnld"
SEP = "\t"


def parse_url(url: str) -> tuple[str, str, str]:
    """(blog, post id or '', comma-separated tags or '')."""
    u = urllib.parse.urlparse(url)
    parts = [p for p in u.path.split("/") if p]
    if not parts:
        raise ValueError("the Boosty URL has no blog name")
    blog = parts[0]
    post = parts[2] if len(parts) >= 3 and parts[1] == "posts" else ""
    q = urllib.parse.parse_qs(u.query)
    tags = (q.get("postsTagsIds") or q.get("tags_ids") or [""])[0]
    return blog, post, tags


def blog_and_tags_url(blog: str, tags: str = "") -> str:
    return f"https://boosty.to/{blog}" + (f"?postsTagsIds={tags}" if tags else "")


def _token_from_browser(browser: str) -> str:
    try:
        from yt_dlp.cookies import extract_cookies_from_browser
    except ImportError:
        print("WARNING: Boosty cookies need the yt-dlp Python package (pip install yt-dlp)", file=sys.stderr)
        return ""
    try:
        jar = extract_cookies_from_browser(browser)
    except Exception as e:  # noqa: BLE001 — any cookie reading error
        print(f"ERROR: Failed to load cookies from {browser}: {e}", file=sys.stderr)
        sys.exit(2)
    for c in jar:
        if c.name == "auth" and "boosty.to" in (c.domain or ""):
            try:
                return json.loads(urllib.parse.unquote(c.value)).get("accessToken", "")
            except ValueError:
                return ""
    return ""


def _get(url: str, token: str) -> dict:
    headers = {"User-Agent": UA, "Accept": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def _emit(post: dict, blog: str, index: int) -> tuple[int, int]:
    """Print a post's videos. Returns (printed, locked)."""
    videos = [d for d in post.get("data") or [] if d.get("type") in VIDEO_TYPES and d.get("id")]
    if not videos:
        return 0, 0
    if not post.get("hasAccess", True):
        return 0, len(videos)
    ts = post.get("publishTime") or post.get("createdAt")
    date = dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y%m%d") if ts else ""
    url = f"https://boosty.to/{blog}/posts/{post['id']}"
    title = (post.get("title") or "").replace("\t", " ").replace("\n", " ").strip()
    for i, v in enumerate(videos, 1):
        t = title if len(videos) == 1 else f"{title} ({i}/{len(videos)})"
        print(SEP.join([v["id"], t, date, blog, str(index), url]), flush=True)
    return len(videos), 0


def list_videos(url: str, browser: str | None = None) -> int:
    blog, post_id, tags = parse_url(url)
    token = _token_from_browser(browser) if browser else ""
    shown = locked = 0
    if post_id:
        post = _get(f"{API}/{blog}/post/{post_id}", token)
        s, l = _emit(post, blog, 1)
        shown, locked = s, l
    else:
        offset = None
        index = 0
        while True:
            q = {"limit": "100"}
            if tags:
                q["tags_ids"] = tags
            if offset:
                q["offset"] = offset
            resp = _get(f"{API}/{blog}/post/?{urllib.parse.urlencode(q)}", token)
            for post in resp.get("data") or []:
                index += 1
                s, l = _emit(post, blog, index)
                shown += s
                locked += l
            extra = resp.get("extra") or {}
            offset = extra.get("offset")
            if extra.get("isLast", True) or not offset:
                break
    if locked:
        msg = f"Boosty: {locked} videos need sign-in (paid posts)"
        if shown == 0 and not token:
            print(f"ERROR: {msg}. Login required, use --cookies-from-browser", file=sys.stderr)
            return 1
        print(f"WARNING: {msg}" + ("" if token else " — set a browser signed in to Boosty in the project settings"),
              file=sys.stderr)
    return 0


def main(argv: list[str]) -> int:
    args = list(argv)
    browser = None
    if "--cookies-from-browser" in args:
        i = args.index("--cookies-from-browser")
        browser = args[i + 1]
        del args[i:i + 2]
    if len(args) != 2 or args[0] != "list":
        print(__doc__, file=sys.stderr)
        return 2
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        return list_videos(args[1], browser)
    except urllib.error.HTTPError as e:
        print(f"ERROR: Boosty API: HTTP Error {e.code}: {e.reason}", file=sys.stderr)
    except (urllib.error.URLError, OSError, ValueError) as e:
        print(f"ERROR: Boosty: {e}", file=sys.stderr)
    return 1


BOOSTY_RE = re.compile(r"https?://(?:www\.)?boosty\.to/", re.IGNORECASE)

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
