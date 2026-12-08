"""Tier 1 tools: native commands and AppleScript (fast, exact, no screen parsing).

Each returns a short result string for the model. Arguments are validated here, because the
model's arguments are untrusted (they may come from text it read on screen).
"""

import asyncio
import difflib
import re
import urllib.parse
from pathlib import Path

from bumblebee.agent.executor import Tool

APP_DIRS = [Path("/Applications"), Path("/System/Applications"), Path.home() / "Applications"]
ALIASES = {  # what people say → the app's real name
    "vs code": "Visual Studio Code", "vscode": "Visual Studio Code", "code": "Visual Studio Code",
    "chrome": "Google Chrome", "google chrome": "Google Chrome", "terminal": "Terminal",
    "settings": "System Settings", "notes": "Notes", "finder": "Finder", "mail": "Mail",
}  # fmt: skip
CMD_SECS = 10.0


def installed_apps() -> list[str]:
    names = []
    for d in APP_DIRS:
        if d.is_dir():
            names += [p.stem for p in d.glob("*.app")] + [p.stem for p in d.glob("*/*.app")]
    return sorted(set(names) | {"Finder"})


def resolve_app(said: str, apps: list[str] | None = None) -> str | None:
    """'vs code' → 'Visual Studio Code'; exact, alias, prefix, then fuzzy (≥ 0.75)."""
    apps = apps if apps is not None else installed_apps()
    s = re.sub(r"\s+", " ", said.strip().lower().removesuffix(".app"))
    by_lower = {a.lower(): a for a in apps}
    if s in by_lower:
        return by_lower[s]
    if s in ALIASES and ALIASES[s].lower() in by_lower:
        return by_lower[ALIASES[s].lower()]
    starts = [a for a in apps if a.lower().startswith(s)] if len(s) >= 3 else []
    if len(starts) == 1:
        return starts[0]
    close = difflib.get_close_matches(s, list(by_lower), n=1, cutoff=0.75)
    return by_lower[close[0]] if close else None


async def _cmd(*argv: str) -> str:
    """Run a command; on cancel (barge-in / kill switch) kill it before re-raising."""
    proc = await asyncio.create_subprocess_exec(
        *argv, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
    )
    try:
        out, err = await asyncio.wait_for(proc.communicate(), CMD_SECS)
    except (asyncio.CancelledError, TimeoutError):
        proc.kill()
        raise
    if proc.returncode != 0:
        raise RuntimeError(err.decode(errors="replace").strip()[:200] or f"exit {proc.returncode}")
    return out.decode(errors="replace").strip()


async def open_app(args: dict) -> str:
    app = resolve_app(str(args.get("name", "")))
    if app is None:
        raise RuntimeError(f"no app called '{args.get('name', '')}' is installed")
    await _cmd("open", "-a", app)
    return f"opened {app}"


def _web_url(url: str) -> str:
    u = urllib.parse.urlparse(url if "://" in url else "https://" + url)
    if u.scheme not in ("http", "https") or not u.netloc or " " in u.netloc:
        raise RuntimeError("only http(s) addresses")
    return u.geturl()


async def open_url(args: dict) -> str:
    url = _web_url(str(args.get("url", "")))
    await _cmd("open", "-a", "Google Chrome", url)
    return f"opened {urllib.parse.urlparse(url).netloc} in Chrome"


async def web_search(args: dict) -> str:
    q = str(args.get("query", "")).strip()[:200]
    if not q:
        raise RuntimeError("empty query")
    await _cmd(
        "open",
        "-a",
        "Google Chrome",
        "https://www.google.com/search?q=" + urllib.parse.quote_plus(q),
    )
    return f"searched Google for '{q}' in Chrome"


def _as_posix_files(paths: list) -> list[str]:
    out = []
    for p in paths:
        f = Path(str(p)).expanduser()
        if not f.is_absolute() or not f.exists():
            raise RuntimeError(f"not a file: {p}")
        out.append(str(f))
    return out


async def trash_files(args: dict) -> str:
    files = _as_posix_files(args.get("paths") or [])
    items = ", ".join(f'POSIX file "{f}"' for f in (s.replace('"', '\\"') for s in files))
    await _cmd("osascript", "-e", f'tell application "Finder" to delete {{{items}}}')
    return f"moved {len(files)} file(s) to Trash (undo: put back from Trash)"


def _trash_readback(args: dict) -> str:
    names = [Path(str(p)).name for p in args.get("paths") or []]
    if len(names) == 1:
        return f"'{names[0]}' को Trash में डाल दूँ?"
    return f"ये {len(names)} files Trash में डाल दूँ: {', '.join(names[:3])}?"


def default_tools() -> list[Tool]:
    # Descriptions are sent on every request (tokens, Groq TPM): keep them short.
    only_asked = "Only when the user asks you to do it, not when they ask about it."
    return [
        Tool(
            "open_app", "reversible",
            f"Open or switch to a Mac app. {only_asked}",
            {"name": {"type": "string", "description": "app name as said, e.g. 'VS Code'"}},
            open_app, required=["name"],
        ),
        Tool(
            "open_url", "reversible",
            f"Open a website by its name or address in Chrome, e.g. 'github खोलो'. {only_asked}",
            {"url": {"type": "string", "description": "e.g. 'github.com'"}},
            open_url, required=["url"],
        ),
        Tool(
            "web_search", "reversible",
            f"Search Google in Chrome for a topic or question. {only_asked}",
            {"query": {"type": "string"}},
            web_search, required=["query"],
        ),
        Tool(
            "trash_files", "consequential",
            "Move files the user pointed at or selected to the Trash. Paths only from the "
            f"'file:' lines of what the user points at. {only_asked}",
            {"paths": {"type": "array", "items": {"type": "string"}}},
            trash_files, required=["paths"], readback=_trash_readback, files_arg="paths",
        ),
    ]  # fmt: skip
