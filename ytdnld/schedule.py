"""Automatic checks: when the next check is due and whether downloads are allowed right now."""
from __future__ import annotations

import re
from datetime import datetime, time, timedelta

FMT = "%Y-%m-%d %H:%M"
WINDOW_RE = re.compile(r"^\s*(\d{1,2}):(\d{2})\s*-\s*(\d{1,2}):(\d{2})\s*$")


def parse_time(s: str) -> datetime | None:
    try:
        return datetime.strptime(s.strip(), FMT)
    except (ValueError, AttributeError):
        return None


def format_time(t: datetime) -> str:
    return t.strftime(FMT)


def next_check(last: str, hours: int, now: datetime) -> datetime | None:
    """When the next automatic check runs; None if automatic checks are off."""
    if not hours or hours <= 0:
        return None
    t = parse_time(last)
    if t is None or t > now:  # never checked, or the clock went back
        return now
    return t + timedelta(hours=hours)


def is_due(last: str, hours: int, now: datetime) -> bool:
    nxt = next_check(last, hours, now)
    return nxt is not None and nxt <= now


def parse_window(text: str) -> tuple[time, time] | None:
    """"01:00-07:00" -> (01:00, 07:00); None if the text is not a valid window."""
    m = WINDOW_RE.match(text or "")
    if not m:
        return None
    h1, m1, h2, m2 = map(int, m.groups())
    if not (0 <= h1 <= 23 and 0 <= h2 <= 24 and 0 <= m1 <= 59 and 0 <= m2 <= 59):
        return None
    return time(h1, m1), (time(23, 59, 59) if h2 == 24 else time(h2, m2))


def in_window(text: str, now: datetime) -> bool:
    """Is `now` inside the daily window? Windows may cross midnight ("23:00-06:00").
    An invalid or empty window means "any time"."""
    w = parse_window(text)
    if w is None:
        return True
    start, end = w
    t = now.time()
    if start == end:
        return True
    if start < end:
        return start <= t < end
    return t >= start or t < end
