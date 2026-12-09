"""Run code the agent wrote inside a macOS Seatbelt sandbox (concept 24, D-038).

The kernel, not the prompt, decides what a script may touch:
- no network at all;
- writes only inside the job folder (its `out/` holds the results, `tmp/` is scratch);
- no reads anywhere in the home folder except the job folder, the files the user chose, and
  the Python runtime; the rest of the system (/System, /usr, /Library…) stays readable so
  `sips`, `textutil` and PDFKit work;
- no talking to other apps (C-038): Apple Events are denied and only a short list of system
  services can be reached over Mach IPC, so no clipboard, no `open` (which would let Chrome
  fetch a URL for us), no `osascript` driving Mail. Effects outside the sandbox go through
  the agent's tools, where the risk gate is;
- a clean environment: no API keys, HOME and TMPDIR point into the job folder.
A script that runs past its timeout, or whose step is cancelled ("ruko"), is killed with its
whole process group.
"""

import asyncio
import os
import signal
import sys
import time
from dataclasses import dataclass
from pathlib import Path

SANDBOX_EXEC = "/usr/bin/sandbox-exec"
OUTPUT_CHARS = 2000  # what goes back to the model per step: the tail, where errors are
# The Mach services a script may reach: preferences, logging, user lookup, fonts. Enough for
# Python, Pillow, PDFKit (incl. Quartz filters), sips, textutil, cupsfilter, zip (Dec 10).
MACH_ALLOWED = (
    "com.apple.cfprefsd.daemon", "com.apple.cfprefsd.agent", "com.apple.system.logger",
    "com.apple.logd", "com.apple.system.opendirectoryd.libinfo", "com.apple.FontServer",
    "com.apple.fonts", "com.apple.FontObjectsServer", "com.apple.CoreServices.coreservicesd",
)  # fmt: skip


def _q(p: Path | str) -> str:
    """A path as an SBPL string literal."""
    return '"' + str(p).replace("\\", "\\\\").replace('"', '\\"') + '"'


def _real(p: Path | str) -> Path:
    return Path(p).expanduser().resolve()  # Seatbelt matches real paths (/tmp → /private/tmp)


def runtime_paths() -> list[Path]:
    """Where this Python and its packages live (often under ~: uv, .venv)."""
    return sorted({_real(sys.prefix), _real(sys.base_prefix), _real(sys.executable).parent})


@dataclass
class Job:
    dir: Path
    inputs: list[Path]  # the files the user chose: readable, never writable
    searches: int = 0  # web searches this task has made
    declined: bool = False  # the user said no to a consequential step in this task

    @classmethod
    def create(cls, root: Path, job_id: str, inputs: list[str | Path]) -> "Job":
        d = _real(root) / job_id
        for sub in ("out", "tmp", "home"):
            (d / sub).mkdir(parents=True, exist_ok=True)
        return cls(d, [_real(p) for p in inputs])

    @property
    def out(self) -> Path:
        return self.dir / "out"

    def profile(self) -> str:
        home = _real(Path.home())
        readable = [self.dir, *runtime_paths()]
        allow_read = " ".join(f"(subpath {_q(p)})" for p in readable)
        allow_files = " ".join(f"(literal {_q(p)})" for p in self.inputs)
        return "\n".join(
            [
                "(version 1)",
                "(allow default)",
                "(deny network*)",
                "(deny file-write*)",
                f'(allow file-write* (subpath {_q(self.dir)}) (literal "/dev/null"))',
                f"(deny file-read* (subpath {_q(home)}))",
                f"(allow file-read* {allow_read} {allow_files})",
                "(allow file-read-metadata)",  # stat() on parent folders, for path resolution
                "(deny appleevent-send)",
                "(deny mach-lookup)",
                "(allow mach-lookup (global-name " + " ".join(_q(m) for m in MACH_ALLOWED) + "))",
            ]
        )

    def env(self) -> dict[str, str]:
        bin_dirs = [str(_real(sys.executable).parent), "/usr/bin", "/bin", "/usr/sbin", "/sbin"]
        return {
            "PATH": ":".join(dict.fromkeys(bin_dirs)),
            "HOME": str(self.dir / "home"),
            "TMPDIR": str(self.dir / "tmp") + "/",
            "LANG": "en_US.UTF-8",
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONUNBUFFERED": "1",
        }


@dataclass
class Result:
    code: int | None  # None: killed (timeout)
    output: str  # stdout + stderr, tail only
    ms: float
    timed_out: bool = False

    def for_model(self) -> dict:
        r = {"exit_code": self.code, "output": self.output, "ms": round(self.ms)}
        if self.timed_out:
            r["error"] = "timed out and was killed; do less per step or use a faster tool"
        return r


def _kill(proc: asyncio.subprocess.Process):
    try:
        os.killpg(proc.pid, signal.SIGKILL)  # the script and everything it started
    except (ProcessLookupError, PermissionError):
        pass


async def run(job: Job, argv: list[str], secs: float = 30.0) -> Result:
    """Run argv in the sandbox with the job folder as the working directory."""
    t0 = time.perf_counter()
    proc = await asyncio.create_subprocess_exec(
        SANDBOX_EXEC, "-p", job.profile(), *argv,
        cwd=job.dir, env=job.env(), start_new_session=True,
        stdin=asyncio.subprocess.DEVNULL,
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT,
    )  # fmt: skip
    try:
        out, _ = await asyncio.wait_for(proc.communicate(), secs)
    except TimeoutError:
        _kill(proc)
        await proc.wait()
        return Result(None, "", (time.perf_counter() - t0) * 1000, timed_out=True)
    except asyncio.CancelledError:  # kill switch: no orphan keeps writing after "ruko"
        _kill(proc)
        raise
    text = out.decode("utf-8", "replace")
    if len(text) > OUTPUT_CHARS:
        text = "…" + text[-OUTPUT_CHARS:]
    return Result(proc.returncode, text, (time.perf_counter() - t0) * 1000)


async def run_python(job: Job, code: str, step: int, secs: float = 30.0) -> Result:
    script = job.dir / f"step_{step:02d}.py"
    await asyncio.to_thread(script.write_text, code)
    return await run(job, [sys.executable, "-I", str(script)], secs)


async def run_shell(job: Job, command: str, secs: float = 30.0) -> Result:
    return await run(job, ["/bin/sh", "-c", command], secs)
