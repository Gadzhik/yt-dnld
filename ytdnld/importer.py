"""Recognise an already downloaded folder: URLs, archives, name template, update script, video titles."""
from __future__ import annotations

import csv
import re
from dataclasses import dataclass, field
from pathlib import Path

from . import archive as arch
from .catalog import Catalog
from .i18n import tr
from .boosty import blog_and_tags_url
from .project import DATA_DIR, KNOWN_HOSTS, Project, Source, host_name, normalize_url, playlist_id, source_kind

SCRIPT_EXT = {".ps1", ".bat", ".cmd", ".sh"}
TEXT_EXT = SCRIPT_EXT | {".txt", ".conf", ".cfg"}
VIDEO_EXT = {".mp4", ".mkv", ".webm", ".m4v", ".mov", ".avi"}
GENERIC_NAMES = {"youtube", "videos", "video", "yt", "downloads"}

URL_RE = re.compile(r"https?://[^\s\"'`<>)|]+", re.IGNORECASE)
# Boosty: blog name from any link — a post, the blog or the API.
BOOSTY_BLOG_RE = re.compile(r"(?:api\.boosty\.to/v1/blog|boosty\.to)/([\w.-]+)", re.IGNORECASE)
VIDEO_HOSTS = {name for name in KNOWN_HOSTS.values()} - {"YouTube", "Boosty"}
OUT_RE = re.compile(r"(?:^|\s)(?:-o|--output)\s+([\"'])(.+?)\1")
LANGS_RE = re.compile(r"--sub-langs[\"']?[\s,]*[\"']?([\w,.-]+)")
BROWSER_RE = re.compile(r"--cookies-from-browser[\"']?\s*,?\s*[\"']?(\w+)")
PS_VAR_RE = re.compile(r"^\s*\$(\w+)\s*=\s*['\"]([^'\"$]*)['\"]", re.MULTILINE)
SH_VAR_RE = re.compile(r"^\s*(\w+)=['\"]?([^'\"$\s]*)['\"]?\s*$", re.MULTILINE)
ID_IN_NAME_RE = re.compile(r"\[([\w-]{6,})\]")  # "[id]" in a file name (YouTube, Boosty, ...)

# Signs of custom logic in a script — then the project keeps using its own script.
SPECIAL_RE = re.compile(
    r"index\.csv|Import-Csv|ffmpeg\s|ffprobe|translate_subs|\.py\b|--skip-download|-FixSubs|SubsOnly",
    re.IGNORECASE)
# API calls are custom logic unless it is the Boosty API (yt-dnld handles that itself).
API_RE = re.compile(r"Invoke-RestMethod|Invoke-WebRequest|curl\s|wget\s", re.IGNORECASE)


@dataclass
class ImportResult:
    project: Project
    notes: list[str] = field(default_factory=list)
    archives: list[str] = field(default_factory=list)
    non_youtube: bool = False


def _read(p: Path) -> str:
    for enc in ("utf-8-sig", "cp1251", "latin-1"):
        try:
            return p.read_text(encoding=enc)
        except (UnicodeDecodeError, OSError):
            continue
    return ""


def _strip_comment_lines(text: str) -> str:
    out, in_block = [], False
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("<#"):
            in_block = True
        if in_block:
            if "#>" in s:
                in_block = False
            continue
        if s.startswith("#") or s.lower().startswith("rem ") or s.startswith("::"):
            continue
        out.append(line)
    return "\n".join(out)


def _valid_url(url: str) -> bool:
    if re.search(r"[$%{}]", url):
        return False  # a variable in a script, not a real URL
    pid = playlist_id(url)
    if pid is not None and (len(pid) < 10 or set(pid.upper()) <= {"X"}):
        return False  # placeholders like list=XXXX
    kind = source_kind(url)
    if kind == "video":
        return bool(re.search(r"(?:v=|youtu\.be/|/shorts/)[\w-]{11}", url))
    if kind == "site":
        # other video hosts — known ones only (scripts are full of github, winget, ... links)
        return host_name(url) in VIDEO_HOSTS
    return kind in ("channel", "playlist")


def _expand_vars(value: str, text: str) -> str:
    vars_ = {k: v for k, v in PS_VAR_RE.findall(text)}
    vars_.update({k: v for k, v in SH_VAR_RE.findall(text) if k not in vars_})
    value = value.replace("%%", "%")
    for k, v in vars_.items():
        value = re.sub(r"\$\{?" + re.escape(k) + r"\}?(?!\w)", lambda _m: v, value)
    return value


def _pick_script(files: list[Path], exts: tuple[str, ...]) -> Path | None:
    cands = [f for f in files if f.suffix.lower() in exts]
    if not cands:
        return None

    def score(f: Path) -> tuple:
        t = _read(f).lower()
        return ("yt-dlp" in t or "youtube" in t or "boosty" in t,
                -len(f.parts),  # all else equal, closer to the project root
                f.suffix.lower() == exts[0],
                any(w in f.stem.lower() for w in ("update", "download", "обнов")),
                len(t))
    best = max(cands, key=score)
    t = _read(best).lower()
    if "yt-dlp" in t:
        return best
    # .cmd/.bat that just start a .ps1 next to them
    m = re.search(r"([\w .-]+\.ps1)", t)
    if m and (best.parent / m.group(1)).exists():
        return best
    return None


MAX_DEPTH = 3
SKIP_DIRS = {DATA_DIR, ".venv", "venv", "node_modules", "__pycache__", ".git", "logs", "$recycle.bin"}


def walk_files(folder: Path, max_depth: int = MAX_DEPTH) -> list[Path]:
    """Files of a folder and its sub-folders up to max_depth levels (no video files, no service folders).
    Shallow files come first — they matter more when picking the script and template."""
    out: list[Path] = []
    level = [folder]
    for depth in range(max_depth + 1):
        nxt = []
        for d in level:
            try:
                entries = sorted(d.iterdir(), key=lambda x: x.name.lower())
            except OSError:
                continue
            for e in entries:
                try:
                    if e.is_file():
                        if e.suffix.lower() not in VIDEO_EXT:
                            out.append(e)
                    elif e.is_dir() and depth < max_depth and not e.name.startswith(".") \
                            and e.name.lower() not in SKIP_DIRS:
                        nxt.append(e)
                except OSError:
                    pass
        level = nxt
    return out


def _rel(p: Path, folder: Path) -> str:
    try:
        r = str(Path(p).resolve().relative_to(folder))
    except ValueError:
        r = str(p)
    return "" if r == "." else r.replace("\\", "/")


def scan(folder: str | Path, use_saved: bool = True) -> ImportResult:
    """use_saved=False: rescan even if the folder already has .yt-dnld.json
    (name, cookies, audio options and last check date are kept from the saved project)."""
    folder = Path(folder).resolve()
    saved = None
    if Project.exists_in(folder):
        try:
            saved = Project.load(folder)
        except (OSError, ValueError, TypeError):
            saved = None
    if saved and use_saved and (saved.sources or (saved.mode == "script" and saved.script)):
        return ImportResult(saved, [tr("Found .yt-dnld.json — settings were taken from it.")])
    r = _scan(folder)
    if saved:
        r.project.name = saved.name or r.project.name
        r.project.last_check = saved.last_check
        r.project.media, r.project.audio_format = saved.media, saved.audio_format
        r.project.audio_dir = saved.audio_dir
        if saved.cookies_browser and not r.project.cookies_browser:
            r.project.cookies_browser = saved.cookies_browser
        r.notes.insert(0, tr("Folder rescanned (old project settings replaced with what was found)."))
    return r


def _boosty_sources(folder: Path, blogs: list[str], archives: list[Path], texts: list[str]) -> list[Source]:
    """Boosty sources: one per folder with a "boosty ..." archive (tags come from the script, as in
    "'Java' = '1001,2002'"), otherwise one source per blog."""
    if not blogs:
        return []
    blog = blogs[0]
    out = []
    for a in archives:
        if arch.extractor_of(a) != "boosty":
            continue
        sub = a.parent
        tags = ""
        if sub != folder:
            pat = re.compile(r"['\"]?" + re.escape(sub.name) + r"['\"]?\s*[=:]\s*['\"]([\d, ]+)['\"]")
            for t in texts:
                if m := pat.search(t):
                    tags = m.group(1).replace(" ", "")
                    break
        out.append(Source(blog_and_tags_url(blog, tags), _rel(a, folder), _rel(sub, folder)))
    if not out:
        out = [Source(blog_and_tags_url(b)) for b in blogs]
    return out


def _scan(folder: Path) -> ImportResult:

    notes: list[str] = []
    files = walk_files(folder)  # root + sub-folders (up to MAX_DEPTH)
    subdirs = [d for d in folder.iterdir() if d.is_dir() and d.name != DATA_DIR and not d.name.startswith(".")]

    # ---------- archives ----------
    archives: list[Path] = [f for f in files if f.suffix.lower() == ".txt" and arch.is_archive_file(f)]
    non_youtube = any(arch.extractor_of(a) not in ("youtube", "") for a in archives)
    blogs: list[str] = []
    template_dir = folder  # folder of the script the template came from (paths are relative to it)

    # ---------- URLs and settings from scripts ----------
    urls: list[str] = []
    special = False
    template = langs = browser = ""
    script_texts: dict[Path, str] = {}
    for f in files:
        if f.suffix.lower() not in TEXT_EXT or f in archives:
            continue
        text = _read(f)
        script_texts[f] = text
        clean = _strip_comment_lines(text) if f.suffix.lower() != ".txt" else "\n".join(
            l for l in text.splitlines() if not l.strip().startswith("#"))
        for b in BOOSTY_BLOG_RE.findall(clean):
            if b.lower() not in ("v1", "api", "static_store", "posts", "media_store") and b not in blogs:
                blogs.append(b)
        for u in URL_RE.findall(clean):
            u = u.rstrip(".,;")
            if _valid_url(u):
                nu = normalize_url(u)
                if nu not in urls:
                    urls.append(nu)
        if f.suffix.lower() in SCRIPT_EXT:
            if "boosty" in text.lower():
                non_youtube = True
            if SPECIAL_RE.search(clean) or (API_RE.search(clean) and "boosty" not in clean.lower()):
                special = True
            if len(re.findall(r"(?<![\w-])yt-dlp(?:\.exe)?\s", clean)) > 1:
                special = True  # several yt-dlp calls — multi-step logic
            m = OUT_RE.search(clean)
            if m and not template:
                t = _expand_vars(m.group(2), text)
                if "$" not in t and "%(" in t:
                    template, template_dir = t, f.parent
        if not langs and (m := LANGS_RE.search(text)):
            langs = m.group(1)
        if not browser and (m := BROWSER_RE.search(_strip_comment_lines(text))):
            browser = m.group(1).lower()

    # ---------- video folder and template ----------
    video_dir = ""
    if template and "/" in template.replace("\\", "/"):
        head, tail = template.replace("\\", "/").split("/", 1)
        if "%(" not in head:
            video_dir, template = _rel(template_dir / head, folder), tail
    if not video_dir:
        best, best_n = "", 0
        for d in subdirs:
            try:
                n = sum(1 for f in d.rglob("*") if f.suffix.lower() in VIDEO_EXT)
            except OSError:
                n = 0
            if n > best_n:
                best, best_n = d.name, n
        video_dir = best

    # ---------- sources and archives ----------
    sources: list[Source] = []
    by_name = {a.stem: a for a in archives}
    for u in urls:
        a = by_name.get(playlist_id(u) or "")
        sources.append(Source(u, str(a.relative_to(folder)).replace("\\", "/") if a else ""))
    sources += _boosty_sources(folder, blogs, archives, list(script_texts.values()))
    root_archives = [a for a in archives if a.parent == folder]
    main_archive = root_archives[0] if root_archives else (archives[0] if len(archives) == 1 else None)
    if main_archive is None and archives and not all(s.archive for s in sources):
        main_archive = archives[0]

    # ---------- scripts ----------
    sw = _pick_script(files, (".ps1", ".cmd", ".bat"))
    sl = _pick_script(files, (".sh",))
    mode = "script" if (special or not sources) and (sw or sl) else "builtin"

    name = folder.name
    if name.lower() in GENERIC_NAMES and folder.parent.name:
        name = f"{folder.parent.name} {folder.name}"

    p = Project(
        folder=str(folder), name=name, sources=sources, mode=mode,
        archive=str(main_archive.relative_to(folder)).replace("\\", "/") if main_archive else "archive.txt",
        video_dir=video_dir, output_template=template,
        subs_langs=langs if langs else "", embed_subs=bool(langs),
        embed_thumbnail=False, cookies_browser=browser,
        script_windows=_rel(sw, folder) if sw else "", script_linux=_rel(sl, folder) if sl else "",
    )
    used = {p.archive} | {s.archive for s in sources if s.archive}
    p.extra_archives = [r for r in (str(a.relative_to(folder)).replace("\\", "/") for a in archives) if r not in used]
    # container from existing files
    if video_dir:
        try:
            exts = [f.suffix.lower() for f in (folder / video_dir).rglob("*") if f.suffix.lower() in VIDEO_EXT]
            if exts.count(".mkv") > exts.count(".mp4"):
                p.container = "mkv"
        except OSError:
            pass

    if not sources:
        notes.append(tr("No video URLs found — checking for updates is unavailable until you add a URL "
                        "(the project script can still be run)."))
    hosts = sorted({s.host for s in sources})
    if hosts:
        notes.append(tr("Host: {hosts}", hosts=", ".join(hosts)))
    if special:
        notes.append(tr("The script has custom logic — by default downloads will run through it."))
    if not archives:
        notes.append(tr("No yt-dlp archive file found — all videos of the channel will count as new."))
    return ImportResult(p, notes, [str(a.relative_to(folder)) for a in archives], non_youtube)


def fill_catalog(project: Project) -> Catalog:
    """Video log from archives + titles from file names and index.csv."""
    cat = Catalog.for_project(project)
    ids = arch.read_all(project.all_archives())
    cat.sync_with_archive(ids)
    folder = project.path
    # index.csv: columns id, title
    for csv_path in folder.glob("*.csv"):
        try:
            with open(csv_path, encoding="utf-8-sig", newline="") as f:
                reader = csv.DictReader(f)
                if reader.fieldnames and "id" in reader.fieldnames and "title" in reader.fieldnames:
                    for row in reader:
                        if row.get("id") in ids:
                            cat.set_info(row["id"], row.get("title", ""))
        except (OSError, csv.Error, UnicodeDecodeError):
            pass
    # file names like "... Title [id].mp4"
    roots = list(dict.fromkeys([project.video_dir_for(None)] + [project.video_dir_for(s) for s in project.sources]))
    try:
        for f in (x for r in roots if r.is_dir() for x in r.rglob("*")):
            if f.suffix.lower() not in VIDEO_EXT:
                continue
            m = ID_IN_NAME_RE.search(f.name)
            if m and m.group(1) in ids:
                stem = f.name[:m.start()].strip()
                title = re.sub(r"^(\d{4}-\d{2}-\d{2}|\d{8}|\d{1,4})\s*-\s*", "", stem).strip()
                e = cat.set_info(m.group(1), title)
                e.file = str(f)
    except OSError:
        pass
    cat.save()
    return cat
