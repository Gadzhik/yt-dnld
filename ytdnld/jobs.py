"""Job queue on top of QProcess: checks, downloads, project scripts, retry with browser cookies."""
from __future__ import annotations

import locale
import os
import shutil
import sys
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from PySide6.QtCore import QObject, QProcess, QProcessEnvironment, Signal

from . import archive as arch
from . import audio as au
from . import ytdlp
from .catalog import DOWNLOADED, IGNORED, UNAVAILABLE, Catalog, now
from .config import IS_WINDOWS, Settings
from .i18n import tr
from .project import Project, Source

PENDING, RUNNING, DONE, FAILED, CANCELLED = "pending", "running", "done", "failed", "cancelled"


def state_label(state: str) -> str:
    return {PENDING: tr("queued"), RUNNING: tr("running"), DONE: tr("done"), FAILED: tr("error"),
            CANCELLED: tr("stopped")}.get(state, state)


def _oem_encoding() -> str:
    if IS_WINDOWS:
        try:
            import ctypes
            return f"cp{ctypes.windll.kernel32.GetOEMCP()}"
        except Exception:
            return "cp866"
    return locale.getpreferredencoding(False) or "utf-8"


_FALLBACK_ENC = _oem_encoding()


def decode(data: bytes) -> str:
    """Process output: UTF-8 first, then the console code page (old Windows scripts)."""
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode(_FALLBACK_ENC, errors="replace")


@dataclass
class Step:
    """One process run. build(browser) returns (program, args)."""
    build: Callable[[str | None], tuple[str, list[str]]]
    label: str = ""
    cookie_capable: bool = True
    on_line: Callable[[str], bool] | None = None  # returns True if the line was consumed
    cwd: str = ""


class Job(QObject):
    changed = Signal(object)
    line = Signal(object, str)
    finished = Signal(object)

    lane = "download"

    def __init__(self, settings: Settings, project: Project | None, title: str):
        super().__init__()
        self.id = uuid.uuid4().hex[:8]
        self.settings = settings
        self.project = project
        self.title = title
        self.state = PENDING
        self.percent: float | None = None
        self.detail = ""
        self.log: list[str] = []
        self.steps: list[Step] = []
        self.step_idx = 0
        self.failed_steps = 0
        self.rate_limited = False
        self.downloaded = 0  # videos downloaded by this job
        self.proc: QProcess | None = None
        self._buf = {0: b"", 1: b""}
        self._step_out: list[str] = []
        # cookies
        pref = (project.cookies_browser if project else "") or ""
        self.browser: str | None = pref if pref and pref != "none" else None
        self.browser_auto = False
        self.tried: set[str] = {self.browser} if self.browser else set()
        self.cookies_allowed = pref != "none"

    @property
    def key(self) -> str:
        return f"{type(self).__name__}:{self.project.folder if self.project else ''}:{self.title}"

    # ---------- lifecycle ----------
    def start(self) -> None:
        self.state = RUNNING
        self.prepare()
        self.changed.emit(self)
        self._run_step()

    def prepare(self) -> None:
        """Subclasses fill self.steps."""

    def cancel(self) -> None:
        if self.state == PENDING:
            self.state = CANCELLED
            self.changed.emit(self)
            self.finished.emit(self)
        elif self.state == RUNNING:
            self.state = CANCELLED
            if self.proc:
                self.proc.kill()

    def emit_log(self, text: str) -> None:
        self.log.append(text)
        if len(self.log) > 5000:
            del self.log[:1000]
        self.line.emit(self, text)

    def _run_step(self) -> None:
        if self.state == CANCELLED or self.step_idx >= len(self.steps):
            self._finish()
            return
        step = self.steps[self.step_idx]
        program, args = step.build(self.browser if step.cookie_capable else None)
        self._step_out = []
        self._buf = {0: b"", 1: b""}
        if step.label:
            self.detail = step.label
        self.emit_log("▶ " + (f"{self.title}: {step.label}" if step.label and step.label != self.title else self.title))
        self.emit_log("   " + tr("Command:") + " " + _command_line(program, args))
        if step.cookie_capable and self.browser:
            self.emit_log(tr("→ using cookies from browser: {b}", b=self.browser))
        p = QProcess()  # no parent: the job may be garbage-collected before Qt deletes the process
        p.setProgram(program)
        p.setArguments(args)
        if step.cwd:
            p.setWorkingDirectory(step.cwd)
        env = QProcessEnvironment.systemEnvironment()
        env.insert("PYTHONIOENCODING", "utf-8")
        env.insert("PYTHONUTF8", "1")
        # so that `python -m ytdnld.boosty` finds the package from any working directory (source form only:
        # the packaged app runs `yt-dnld --boosty`, and its bundle folder must not leak into other Pythons)
        if not getattr(sys, "frozen", False):
            pkg_root = str(Path(__file__).resolve().parents[1])
            env.insert("PYTHONPATH", pkg_root + os.pathsep + env.value("PYTHONPATH", ""))
        p.setProcessEnvironment(env)
        p.readyReadStandardOutput.connect(lambda: self._read(0))
        p.readyReadStandardError.connect(lambda: self._read(1))
        p.finished.connect(self._step_finished)
        p.errorOccurred.connect(self._proc_error)
        self.proc = p
        p.start()
        p.closeWriteChannel()  # `pause` / `Read-Host` in old scripts won't wait for input
        self.changed.emit(self)

    def _proc_error(self, err) -> None:
        if err == QProcess.ProcessError.FailedToStart:
            self.emit_log(tr("Could not start {prog}. Make sure it is installed and on PATH.",
                             prog=self.proc.program() if self.proc else ""))
            self._step_finished(-1, None)

    def _read(self, ch: int) -> None:
        if not self.proc:
            return
        data = self.proc.readAllStandardOutput() if ch == 0 else self.proc.readAllStandardError()
        buf = self._buf[ch] + bytes(data)
        buf = buf.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
        *lines, rest = buf.split(b"\n")
        self._buf[ch] = rest
        for raw in lines:
            self._handle_line(decode(raw), ch)

    def _handle_line(self, text: str, ch: int) -> None:
        if not text.strip():
            return
        step = self.steps[self.step_idx]
        self._step_out.append(text)
        prog = ytdlp.parse_progress(text)
        if prog is not None:
            if prog["percent"] is not None:
                self.percent = prog["percent"]
            eta = tr("ETA {eta}", eta=prog["eta"]) if prog["eta"] else ""
            parts = [x for x in (prog["title"], prog["speed"], eta) if x]
            if parts:
                self.detail = " · ".join(parts)
            self.changed.emit(self)
            return
        if ch == 0 and step.on_line and step.on_line(text):
            return
        self.emit_log(text)

    def _step_finished(self, code, _status=None) -> None:
        if self.proc is None:
            return
        for ch in (0, 1):
            if self._buf[ch]:
                self._handle_line(decode(self._buf[ch]), ch)
                self._buf[ch] = b""
        self.proc.deleteLater()
        self.proc = None
        if self.state == CANCELLED:
            self._finish()
            return
        step = self.steps[self.step_idx]
        out = "\n".join(self._step_out)
        if ytdlp.is_rate_limited(out):
            self.rate_limited = True
        if code != 0 and step.cookie_capable and self._retry_with_cookies(out):
            self._run_step()
            return
        if code != 0 and not self.acceptable(code, out):
            self.failed_steps += 1
            self.emit_log(tr("⚠ Step finished with exit code {code}", code=code))
        elif code == 0 and self.browser and self.browser_auto:
            self.cookies_worked(self.browser)
        self.step_done(step, code, out)
        self.step_idx += 1
        self._run_step()

    def acceptable(self, code: int, out: str) -> bool:
        """Subclasses: True if a non-zero exit code is not an error of this job."""
        return False

    def _retry_with_cookies(self, out: str) -> bool:
        if not self.cookies_allowed or not self.settings.cookies_fallback:
            return False
        kind = ytdlp.classify_errors(out)
        if kind is None:
            return False
        candidates = [b for b in ytdlp.detect_browsers(self.settings.cookie_browsers) if b not in self.tried]
        if not candidates:
            if kind == "cookie_fail":
                self.emit_log(tr("✖ Could not read cookies from any browser. Close the browser (Chrome/Edge lock "
                                 "their cookie database while open) or sign in to the site in Firefox."))
            elif self.tried:
                self.emit_log(tr("✖ Cookies from these browsers did not help: {list}",
                                 list=", ".join(sorted(self.tried))))
            else:
                self.emit_log(tr("✖ No installed browsers found to take cookies from."))
            return False
        nxt = candidates[0]
        reason = tr("could not read browser cookies") if kind == "cookie_fail" else \
            tr("the site requires sign-in / limited access")
        self.emit_log(tr("↻ Error ({reason}). Retrying with cookies from: {b}", reason=reason, b=nxt))
        self.tried.add(nxt)
        self.browser = nxt
        self.browser_auto = True
        return True

    def cookies_worked(self, browser: str) -> None:
        if self.project and self.project.cookies_browser != browser:
            self.project.cookies_browser = browser
            try:
                self.project.save()
                self.emit_log(tr("✔ Cookies from {b} worked — remembered for this project.", b=browser))
            except OSError:
                pass

    def step_done(self, step: Step, code: int, out: str) -> None:
        """Subclasses handle a step's result."""

    def _finish(self) -> None:
        if self.state != CANCELLED:
            self.state = FAILED if self.failed_steps else DONE
            try:
                self.on_finish()
            except Exception as e:  # never crash the app because of post-processing
                self.emit_log(tr("Error while processing the result: {e}", e=e))
                self.state = FAILED
        if self.state == DONE:
            self.percent = 100.0
        if self.rate_limited and self.state == FAILED:
            self.detail = tr("Rate-limited by the site (HTTP 429) — try again later")
        self.changed.emit(self)
        self.finished.emit(self)

    def on_finish(self) -> None:
        pass


def _q(a: str) -> str:
    shown = a.replace("\t", r"\t").replace("\n", r"\n")  # make tabs/newlines visible
    return f'"{shown}"' if (" " in a or "\t" in a or not a) else shown


def _command_line(program: str, args: list[str]) -> str:
    """Readable command line for the log: `yt-dlp ...` instead of `yt-dlp.EXE ...`."""
    name = Path(program).name
    if name.lower().endswith(".exe"):
        name = name[:-4]
    return " ".join([name] + [_q(a) for a in args])


# ---------------------------------------------------------------- check
class CheckJob(Job):
    lane = "check"

    def __init__(self, settings: Settings, project: Project):
        super().__init__(settings, project, tr("Check"))
        self.listing: dict[str, list[dict]] = {}
        self.new: dict[str, list[dict]] = {}  # source url -> new videos
        self.error = ""

    def prepare(self) -> None:
        exe = ytdlp.ytdlp_exe(self.settings.ytdlp_path)
        for src in self.project.active_sources:
            if src.kind == "other":
                continue
            items: list[dict] = []
            self.listing[src.url] = items

            def on_line(text, items=items):
                it = ytdlp.parse_list_line(text)
                if it:
                    items.append(it)
                    self.detail = tr("videos found: {n}", n=len(items))
                    if len(items) % 50 == 0:
                        self.changed.emit(self)
                    return True
                return False

            def build(browser, s=src, items=items):
                items.clear()  # retry with cookies starts the list over
                return ytdlp.list_command(s, browser, exe)

            self.steps.append(Step(build, label=src.url, on_line=on_line))

    def on_finish(self) -> None:
        p = self.project
        cat = Catalog.for_project(p)
        union = arch.read_all(p.all_archives())
        total_new = 0
        for src in p.active_sources:
            items = self.listing.get(src.url)
            if not items:
                continue
            own = arch.read_ids(p.archive_for(src))
            cat.apply_listing(items, union, src.url)
            new = [it for it in items if it["id"] not in own and cat.entries[it["id"]].status not in IGNORED]
            self.new[src.url] = new
            total_new += len(new)
        cat.sync_with_archive(union)
        cat.save()
        self.detail = tr("new videos: {n}", n=total_new) if not self.failed_steps else \
            tr("new: {n}, with errors (see log)", n=total_new)
        if self.failed_steps and not any(self.listing.values()):
            self.error = tr("could not get the video list")
        else:  # a failed check must not look like a fresh one
            p.last_check = now()
            p.save()

    @property
    def new_count(self) -> int:
        return sum(len(v) for v in self.new.values())


# ---------------------------------------------------------------- download
class DownloadJob(Job):
    def __init__(self, settings: Settings, project: Project, src: Source, only: list[dict] | None = None,
                 audio: str = ""):
        """audio = download as audio in this format, whatever the project setting is."""
        self.audio = audio or (project.audio_format if project.media == "audio" else "")
        self.done_ids: list[str] = []
        self.unavailable: dict[str, bool] = {}  # private / removed videos: {id: private?}
        self._private_retry = False  # cookies are being tried only because of private videos
        if self.audio:
            label = tr("Download audio ({n})", n=len(only)) if only else tr("Download audio")
        else:
            label = tr("Download ({n})", n=len(only)) if only else tr("Download")
        super().__init__(settings, project, label + ": " + _short(src.url))
        self.src = src
        self.only = only
        self.listed: list[dict] | None = None
        self.done_file = project.data_dir / f"done-{self.id}.tsv"
        self.batch_file = project.data_dir / f"batch-{self.id}.txt"

    def prepare(self) -> None:
        exe = ytdlp.ytdlp_exe(self.settings.ytdlp_path)
        p, src = self.project, self.src
        (p.audio_dir_for(src) if self.audio else p.video_dir_for(src)).mkdir(parents=True, exist_ok=True)
        self.skipped = {e.id for e in Catalog.for_project(p).entries.values() if e.status in IGNORED}
        self._exe = exe
        if not ytdlp.ffmpeg_available():
            self.emit_log(tr("⚠ ffmpeg not found — merging video/audio and embedding subtitles will not work."))
        if src.kind == "boosty" and not self.only:
            # Boosty has no playlist view of a blog: list videos first, then download new posts by URL.
            self.listed = []

            def on_line(text):
                it = ytdlp.parse_list_line(text)
                if it:
                    self.listed.append(it)
                    return True
                return False

            def build_list(browser):
                self.listed.clear()
                return ytdlp.list_command(src, browser, exe)
            self.steps.append(Step(build_list, label=tr("Boosty video list"), on_line=on_line))
            return
        self._add_download_step()

    def _add_download_step(self) -> None:
        p, src, exe = self.project, self.src, self._exe
        batch = self.batch_file if self.only and ytdlp.use_batch(src, p.template_for(src)) else None
        skipped = sorted(self.skipped)

        def build(browser):
            return exe, ytdlp.download_args(p, src, self.done_file, browser, self.only, batch, skipped,
                                            self.audio)
        self.steps.append(Step(build, label=src.url, cwd=str(p.path)))

    def _retry_with_cookies(self, out: str) -> bool:
        gone, rest = ytdlp.split_unavailable(out)
        cookie_fail = ytdlp.classify_errors(rest) == "cookie_fail"
        if not cookie_fail:
            self.unavailable = gone  # (a run that could not read cookies says nothing about the videos)
        if rest:
            self._private_retry = self._private_retry and cookie_fail
            return super()._retry_with_cookies(rest)
        # Only unavailable videos: try cookies once, the user may have been given access to a private one.
        if any(gone.values()) and self.browser is None:
            self._private_retry = super()._retry_with_cookies(out)
            return self._private_retry
        return False

    def acceptable(self, code: int, out: str) -> bool:
        gone, rest = ytdlp.split_unavailable(out)
        return code == 1 and (bool(gone) and not rest
                              or self._private_retry and ytdlp.classify_errors(rest) == "cookie_fail")

    def step_done(self, step: Step, code: int, out: str) -> None:
        if code == 0:
            self.unavailable = {}  # cookies opened the private videos
        if self.listed is not None and len(self.steps) == 1:
            have = arch.read_ids(self.project.archive_for(self.src))
            new = [it for it in self.listed if it["id"] not in have and it["id"] not in self.skipped]
            cat = Catalog.for_project(self.project)
            cat.apply_listing(self.listed, arch.read_all(self.project.all_archives()), self.src.url)
            cat.save()
            self.listed = None
            if not new:
                self.emit_log(tr("No new videos."))
                return
            self.emit_log(tr("New videos: {n}", n=len(new)))
            self.only = new
            self._add_download_step()

    def on_finish(self) -> None:
        p = self.project
        cat = Catalog.for_project(p)
        self.done_ids = cat.import_done_file(self.done_file, bool(self.audio))
        n = self.downloaded = len(self.done_ids)
        for vid in self.unavailable:
            if vid in cat.entries and cat.entries[vid].status != DOWNLOADED:
                cat.entries[vid].status = UNAVAILABLE
        cat.sync_with_archive(arch.read_all(p.all_archives()))
        cat.save()
        for f in (self.done_file, self.batch_file):
            f.unlink(missing_ok=True)
        self.detail = tr("downloaded: {n}", n=n)
        if self.unavailable:
            self.detail += " · " + tr("unavailable: {n}", n=len(self.unavailable))
            self.emit_log(tr("Private or removed videos, they will not be tried again: {list}",
                             list=", ".join(self.unavailable)))
        if self.failed_steps:
            self.detail += tr(" (with errors, see log)")

    def _finish(self) -> None:
        if self.state == CANCELLED and self.done_file.exists():
            self.on_finish()  # videos finished before "Stop" keep their titles and file paths in the log
        super()._finish()


# ---------------------------------------------------------------- audio from files on disk
class ConvertJob(Job):
    """Make audio files from downloaded videos with ffmpeg. ids = only these videos; None = the whole project."""
    lane = "convert"

    def __init__(self, settings: Settings, project: Project, fmt: str, ids: list[str] | None = None):
        super().__init__(settings, project, tr("Convert to {f}", f=fmt))
        self.fmt, self.ids = fmt, ids
        self.cookies_allowed = False
        self.converted: dict[str, Path] = {}
        self.items: list[au.Item] = []
        self._tmp: Path | None = None
        self._duration = 0.0

    @property
    def key(self) -> str:
        return super().key + ":" + ",".join(self.ids or [])

    def prepare(self) -> None:
        if not au.tools_available():
            self.emit_log(tr("⚠ ffmpeg not found — it is needed to make audio files."))
            self.failed_steps += 1
            return
        self.items, have, missing = au.plan(self.project, Catalog.for_project(self.project), self.fmt, self.ids)
        if have:
            self.emit_log(tr("Already have this audio: {n}", n=have))
        if missing:
            self.emit_log(tr("⚠ Video files not found on disk: {n}", n=missing))
        for item in self.items:
            self.steps.append(Step(lambda _b, item=item: self._command(item), label=item.src.name,
                                   cookie_capable=False, on_line=self._progress))

    def _command(self, item: au.Item) -> tuple[str, list[str]]:
        info = au.probe(item.src)
        self._duration = info.duration
        self.percent = 100.0 * self.step_idx / len(self.items)
        item.dst.parent.mkdir(parents=True, exist_ok=True)
        # Written under a temporary name: an interrupted conversion never looks like a finished file.
        self._tmp = item.dst.with_name(f"{self.id}.part.{self.fmt}")
        tags = au.tags_for(item.entry, info, item.src, self.project)
        return shutil.which("ffmpeg") or "ffmpeg", au.convert_args(item.src, self._tmp, self.fmt, info, tags)

    def _progress(self, text: str) -> bool:
        key, _, val = text.partition("=")
        if key == "out_time_us" and val.isdigit() and self._duration:
            part = min(1.0, int(val) / 1e6 / self._duration)
            self.percent = 100.0 * (self.step_idx + part) / len(self.items)
            self.changed.emit(self)
        return True

    def step_done(self, step: Step, code: int, out: str) -> None:
        item, tmp = self.items[self.step_idx], self._tmp
        if code == 0 and tmp and tmp.is_file() and tmp.stat().st_size:
            try:
                os.replace(tmp, item.dst)
                self.converted[item.entry.id] = item.dst
                return
            except OSError as e:
                self.emit_log(str(e))
                self.failed_steps += 1
        elif code == 0:
            self.failed_steps += 1
        self._drop_tmp()

    def _drop_tmp(self) -> None:
        if self._tmp:
            try:
                self._tmp.unlink(missing_ok=True)
            except OSError:
                pass

    def _finish(self) -> None:
        self._drop_tmp()  # after "Stop"; a finished file has been renamed already
        if self.converted:
            cat = Catalog.for_project(self.project)
            for vid, f in self.converted.items():
                if vid in cat.entries:
                    cat.entries[vid].audio = str(f)
            try:
                cat.save()
            except OSError as e:
                self.emit_log(tr("Error while processing the result: {e}", e=e))
        self.detail = tr("audio files made: {n}", n=len(self.converted)) + \
            (tr(" (with errors, see log)") if self.failed_steps else "")
        super()._finish()


# ---------------------------------------------------------------- project script
class ScriptJob(Job):
    def __init__(self, settings: Settings, project: Project):
        super().__init__(settings, project, tr("Script: {s}", s=project.script or "—"))
        self.cookies_allowed = False

    def prepare(self) -> None:
        p = self.project
        script = p.path / p.script if p.script else None
        if not script or not script.exists():
            self.emit_log(tr("No update script is set for this OS (or it was not found). Set it in the project "
                             "settings or switch the project to “Download with yt-dnld”."))
            self.failed_steps += 1
            return
        ext = script.suffix.lower()
        if ext == ".ps1":
            ps = "powershell" if IS_WINDOWS else (shutil.which("pwsh") or "pwsh")
            prog, args = ps, ["-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script)]
        elif ext in (".cmd", ".bat"):
            prog, args = os.environ.get("COMSPEC", "cmd.exe"), ["/c", str(script)]
        elif ext == ".sh":
            prog, args = "bash", [str(script)]
        else:
            prog, args = str(script), []
        # Run from the script's own folder: old scripts usually use relative paths.
        self.steps.append(Step(lambda _b: (prog, args), label=p.script, cookie_capable=False, cwd=str(script.parent)))

    def on_finish(self) -> None:
        p = self.project
        cat = Catalog.for_project(p)
        before = cat.count("downloaded")
        cat.sync_with_archive(arch.read_all(p.all_archives()))
        cat.save()
        self.downloaded = cat.count("downloaded") - before
        self.detail = tr("newly downloaded: {n}", n=self.downloaded)


# ---------------------------------------------------------------- arbitrary command
class CommandJob(Job):
    lane = "check"

    def __init__(self, settings: Settings, title: str, program: str, args: list[str]):
        super().__init__(settings, None, title)
        self.program, self.args = program, args
        self.cookies_allowed = False

    def prepare(self) -> None:
        self.steps.append(Step(lambda _b: (self.program, self.args), cookie_capable=False))


class UpdateYtdlpJob(Job):
    """Update yt-dlp: first the built-in `yt-dlp -U` (works for the winget exe too); if that fails on
    Windows, `winget upgrade --force` (winget refuses to touch an exe that updated itself:
    "Portable package has been modified")."""
    lane = "check"

    def __init__(self, settings: Settings, exe: str, winget: bool):
        super().__init__(settings, None, tr("Update yt-dlp"))
        self.exe, self.winget = exe, winget
        self.cookies_allowed = False

    def prepare(self) -> None:
        self.steps.append(Step(lambda _b: (self.exe, ["-U"]), label="yt-dlp -U", cookie_capable=False))

    def step_done(self, step: Step, code: int, out: str) -> None:
        if code != 0 and self.winget and len(self.steps) == 1:
            self.failed_steps -= 1  # don't count the first method's failure, try the second one
            self.emit_log(tr("↻ Trying winget (with --force)…"))
            self.steps.append(Step(lambda _b: ("winget", [
                "upgrade", "--id", "yt-dlp.yt-dlp", "--force", "--silent",
                "--accept-source-agreements", "--accept-package-agreements"]),
                label="winget upgrade --force", cookie_capable=False))


def _short(url: str) -> str:
    return url.replace("https://", "").replace("www.", "")


# ---------------------------------------------------------------- queue
class JobQueue(QObject):
    added = Signal(object)
    changed = Signal(object)
    job_finished = Signal(object)

    LANE_LIMITS = {"check": 3, "convert": 1}  # one conversion at a time: it is heavy on the CPU

    def __init__(self, settings: Settings):
        super().__init__()
        self.settings = settings
        self.jobs: list[Job] = []
        self._retired: list[Job] = []

    def active_keys(self) -> set[str]:
        return {j.key for j in self.jobs if j.state in (PENDING, RUNNING)}

    def submit(self, job: Job) -> Job | None:
        if job.key in self.active_keys():
            return None  # the same job is already queued or running
        job.changed.connect(self.changed)
        job.finished.connect(self._on_finished)
        self.jobs.append(job)
        self.added.emit(job)
        self.pump()
        return job

    def limit(self, lane: str) -> int:
        return self.LANE_LIMITS.get(lane, max(1, int(self.settings.max_parallel)))

    def pump(self) -> None:
        for lane in ("check", "download", "convert"):
            running = sum(1 for j in self.jobs if j.state == RUNNING and j.lane == lane)
            for j in self.jobs:
                if running >= self.limit(lane):
                    break
                if j.state == PENDING and j.lane == lane and not self._project_busy(j):
                    j.start()
                    running += 1

    def _project_busy(self, job: Job) -> bool:
        """A project script never runs in parallel with other jobs of the same project."""
        if not job.project:
            return False
        for j in self.jobs:
            if j is not job and j.state == RUNNING and j.project and j.project.folder == job.project.folder:
                if isinstance(j, ScriptJob) or isinstance(job, ScriptJob):
                    return True
        return False

    def _on_finished(self, job: Job) -> None:
        self.job_finished.emit(job)
        self.pump()

    def cancel_all(self) -> None:
        for j in list(self.jobs):
            if j.state in (PENDING, RUNNING):
                j.cancel()

    def clear_finished(self) -> None:
        # Keep removed jobs alive: Qt may still have deferred events for them.
        self._retired.extend(j for j in self.jobs if j.state not in (PENDING, RUNNING))
        self.jobs = [j for j in self.jobs if j.state in (PENDING, RUNNING)]

    def running(self) -> bool:
        return any(j.state in (PENDING, RUNNING) for j in self.jobs)
