"""Remote notifications: ntfy (https://ntfy.sh or your own server) and Telegram.

Desktop notifications are shown by the UI through the tray icon; this module only talks HTTP, so it is
used from a background thread.
"""
from __future__ import annotations

import json
import threading
import urllib.error
import urllib.parse
import urllib.request

TIMEOUT = 15
USER_AGENT = "yt-dnld"


def _post(url: str, data: bytes, headers: dict[str, str]) -> None:
    req = urllib.request.Request(url, data=data, headers={"User-Agent": USER_AGENT, **headers}, method="POST")
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        r.read()


def ntfy_request(url: str, title: str, text: str) -> tuple[str, bytes, dict[str, str]]:
    """url is the full topic URL, e.g. https://ntfy.sh/my-videos."""
    # Header values must be latin-1: ntfy accepts RFC 2047 encoded titles.
    try:
        title.encode("latin-1")
        t = title
    except UnicodeEncodeError:
        import base64
        t = "=?UTF-8?B?" + base64.b64encode(title.encode()).decode() + "?="
    return url.strip(), text.encode("utf-8"), {"Title": t, "Tags": "arrow_down"}


def telegram_request(token: str, chat_id: str, title: str, text: str) -> tuple[str, bytes, dict[str, str]]:
    url = f"https://api.telegram.org/bot{token.strip()}/sendMessage"
    body = json.dumps({"chat_id": chat_id.strip(), "text": f"{title}\n{text}",
                       "disable_web_page_preview": True}).encode()
    return url, body, {"Content-Type": "application/json"}


def send_remote(settings, title: str, text: str) -> list[str]:
    """Send to every configured service. Returns error messages (empty list = all sent)."""
    jobs = []
    if settings.ntfy_url.strip():
        jobs.append(("ntfy", ntfy_request(settings.ntfy_url, title, text)))
    if settings.telegram_token.strip() and settings.telegram_chat.strip():
        jobs.append(("Telegram", telegram_request(settings.telegram_token, settings.telegram_chat, title, text)))
    errors = []
    for name, (url, data, headers) in jobs:
        try:
            _post(url, data, headers)
        except urllib.error.HTTPError as e:
            errors.append(f"{name}: HTTP {e.code} {e.reason}")
        except (urllib.error.URLError, OSError, ValueError) as e:
            errors.append(f"{name}: {getattr(e, 'reason', e)}")
    return errors


def has_remote(settings) -> bool:
    return bool(settings.ntfy_url.strip() or (settings.telegram_token.strip() and settings.telegram_chat.strip()))


def send_remote_async(settings, title: str, text: str) -> None:
    if has_remote(settings):
        threading.Thread(target=send_remote, args=(settings, title, text), daemon=True).start()
