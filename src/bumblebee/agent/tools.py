"""Tier 1 tools: native commands and AppleScript (fast, exact, no screen parsing).

Each returns a short result string for the model. Arguments are validated here, because the
model's arguments are untrusted (they may come from text it read on screen).
"""

import asyncio
import difflib
import re
import subprocess
import urllib.parse
from datetime import datetime, timedelta
from pathlib import Path

from bumblebee.agent.executor import Tool

APP_DIRS = [Path("/Applications"), Path("/System/Applications"), Path.home() / "Applications"]
ALIASES = {  # what people say → the app's real name
    "vs code": "Visual Studio Code", "vscode": "Visual Studio Code", "code": "Visual Studio Code",
    "chrome": "Google Chrome", "google chrome": "Google Chrome", "terminal": "Terminal",
    "settings": "System Settings", "notes": "Notes", "finder": "Finder", "mail": "Mail",
}  # fmt: skip
CMD_SECS = 10.0


_BUNDLE = "kMDItemContentType == 'com.apple.application-bundle'"
_apps_cache: list[str] | None = None


def installed_apps() -> list[str]:
    """Every app bundle Spotlight knows (≈ 50 ms, cached), wherever it lives: VS Code was in
    ~/Downloads (Dec 8 15:18). The usual folders are the fallback if Spotlight is off."""
    global _apps_cache
    if _apps_cache is not None:
        return _apps_cache
    names = set()
    try:
        out = subprocess.run(
            ["mdfind", _BUNDLE],
            capture_output=True, text=True, timeout=3,
        ).stdout  # fmt: skip
        names = {Path(line).stem for line in out.splitlines() if line.endswith(".app")}
    except (OSError, subprocess.TimeoutExpired):
        pass
    for d in APP_DIRS:
        if d.is_dir():
            names |= {p.stem for p in d.glob("*.app")} | {p.stem for p in d.glob("*/*.app")}
    _apps_cache = sorted(names | {"Finder"})
    return _apps_cache


def _app_path(name: str) -> str:
    """Bundle path for `open`: `open -a` only searches standard folders."""
    try:
        out = subprocess.run(
            ["mdfind", f"{_BUNDLE} && kMDItemFSName == '{name}.app'"],
            capture_output=True, text=True, timeout=3,
        ).stdout.splitlines()  # fmt: skip
        return out[0] if out else name
    except (OSError, subprocess.TimeoutExpired):
        return name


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
    # "Docker Desktop" → Docker: the app's name is the first word(s) of what was said
    heads = [a for a in apps if s.startswith(a.lower() + " ")]
    if heads:
        return max(heads, key=len)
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
    await _cmd("open", "-a", await asyncio.to_thread(_app_path, app))
    return f"opened {app}"


async def quit_app(args: dict) -> str:
    """Quit politely (AppleScript `quit`): apps with unsaved work ask to save, so nothing is
    lost silently. That's why this is `reversible`, not `consequential`."""
    app = resolve_app(str(args.get("name", "")))
    if app is None:
        raise RuntimeError(f"no app called '{args.get('name', '')}' is installed")
    if app == "Finder":
        raise RuntimeError("Finder can't be quit")
    await _cmd("osascript", "-e", f'tell application "{app}" to quit')
    return f"quit {app}"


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


_SELECTION = """tell application "Finder"
    set out to ""
    repeat with f in (get selection as alias list)
        set out to out & POSIX path of f & linefeed
    end repeat
end tell
return out"""


async def finder_selection() -> list[str]:
    """What is selected in Finder, only if Finder is the app in front: a selection left in a
    background window is not what "इसको" means. ≈ 60 ms, run only when a file tool is called."""
    from AppKit import NSWorkspace

    front = NSWorkspace.sharedWorkspace().frontmostApplication()
    if front is None or str(front.bundleIdentifier()) != "com.apple.finder":
        return []
    try:
        out = await _cmd("osascript", "-e", _SELECTION)
    except (RuntimeError, TimeoutError):
        return []
    return [line.rstrip("/") for line in out.splitlines() if line.strip()]


def _trash_done(args: dict, result: str = "") -> str:
    names = [Path(str(p)).name for p in args.get("paths") or []]
    what = f"'{names[0]}'" if len(names) == 1 else f"{len(names)} files"
    return f"{what} Trash में डाल दी। Trash से वापस निकाल सकते हो।"


def _trash_readback(args: dict) -> str:
    names = [Path(str(p)).name for p in args.get("paths") or []]
    if len(names) == 1:
        return f"'{names[0]}' को Trash में डाल दूँ?"
    return f"ये {len(names)} files Trash में डाल दूँ: {', '.join(names[:3])}?"


# --- Reminders (task 3, D-036): the LLM fills slots, code does the date math -------------

WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
_DAY_WORDS = {
    "today": 0, "आज": 0, "aaj": 0,
    "tomorrow": 1, "कल": 1, "kal": 1,
    "day after tomorrow": 2, "परसों": 2, "parson": 2,
}  # fmt: skip
_HI_WEEKDAYS = ["सोमवार", "मंगलवार", "बुधवार", "गुरुवार", "शुक्रवार", "शनिवार", "रविवार"]
NIGHT_ENDS = 4  # before 4 am, "tomorrow" still means today's date: the speaker hasn't slept
_TIME = re.compile(r"^(\d{1,2})(?:[:.](\d{2}))?\s*(am|pm)?$")


def _parse_time(t: str) -> tuple[int, int]:
    m = _TIME.match(t.strip().lower())
    if not m:
        raise RuntimeError(f"time must be HH:MM, got '{t}'")
    h, mi = int(m.group(1)), int(m.group(2) or 0)
    if m.group(3) == "pm" and h < 12:
        h += 12
    elif m.group(3) == "am" and h == 12:
        h = 0
    if not (0 <= h <= 23 and 0 <= mi <= 59):
        raise RuntimeError(f"no such time: '{t}'")
    return h, mi


def _resolve_day(day: str, now: datetime):
    d = day.strip().lower()
    today = now.date()
    if d in _DAY_WORDS:
        n = _DAY_WORDS[d]
        if n and now.hour < NIGHT_ENDS:
            n -= 1
        return today + timedelta(days=n)
    for names in (WEEKDAYS, _HI_WEEKDAYS):
        if d in names:  # its next occurrence, never today
            ahead = (names.index(d) - today.weekday()) % 7 or 7
            return today + timedelta(days=ahead)
    if d.isdigit():  # "15 तारीख": this month if still ahead, else next month
        n = int(d)
        for k in range(3):
            y, mo = today.year + (today.month - 1 + k) // 12, (today.month - 1 + k) % 12 + 1
            try:
                cand = today.replace(year=y, month=mo, day=n)
            except ValueError:
                continue
            if cand >= today:
                return cand
        raise RuntimeError(f"no day {n} in the next months")
    try:
        return datetime.strptime(d, "%Y-%m-%d").date()
    except ValueError:
        raise RuntimeError(f"unknown day '{day}'") from None


def resolve_when(args: dict, now: datetime) -> datetime:
    """Slots → an exact local time. Pure, so the calendar rules are unit-tested."""
    if args.get("in_minutes") not in (None, ""):
        mins = int(args["in_minutes"])
        if not 1 <= mins <= 7 * 24 * 60:
            raise RuntimeError("in_minutes must be 1 to 10080")
        when = now + timedelta(minutes=mins)
        return when.replace(second=0, microsecond=0)
    if not str(args.get("time") or "").strip():
        raise RuntimeError("no time given: ask the user what time")
    h, mi = _parse_time(str(args["time"]))
    day_given = bool(str(args.get("day") or "").strip())
    date = _resolve_day(str(args.get("day") or "today"), now)
    when = datetime(date.year, date.month, date.day, h, mi)
    if when <= now and not day_given:  # "5 बजे" said at 6 pm
        when += timedelta(days=1)
    if when <= now:
        raise RuntimeError("that time has already passed")
    if when > now + timedelta(days=366):
        raise RuntimeError("more than a year away")
    return when


def spoken_when(when: datetime, now: datetime) -> str:
    """'कल, 10 December, शाम 5 बजे': the resolved date, said back so a wrong guess is heard."""
    days = (when.date() - now.date()).days
    date = f"{when.day} {when.strftime('%B')}"
    head = {0: "आज", 1: "कल", 2: "परसों"}.get(days, _HI_WEEKDAYS[when.weekday()])
    h = when.hour
    part = "सुबह" if 4 <= h < 12 else "दोपहर" if h < 16 else "शाम" if h < 20 else "रात"
    h12 = h % 12 or 12
    clock = f"{h12}:{when.minute:02d}" if when.minute else f"{h12}"
    return f"{head}, {date}, {part} {clock} बजे"


_REMIND = """on run argv
    set d to current date
    set day of d to 1
    set year of d to (item 2 of argv) as integer
    set month of d to (item 3 of argv) as integer
    set day of d to (item 4 of argv) as integer
    set time of d to (item 5 of argv) as integer
    tell application "Reminders"
        make new reminder with properties {name:(item 1 of argv), remind me date:d}
    end tell
end run"""


async def add_reminder(args: dict) -> str:
    title = re.sub(r"\s+", " ", str(args.get("title", ""))).strip()[:120]
    if not title:
        raise RuntimeError("no title: ask the user what to remind them about")
    now = datetime.now()
    when = resolve_when(args, now)
    secs = when.hour * 3600 + when.minute * 60
    try:  # the title goes in as argv, never into the script text: no script injection
        await _cmd(
            "osascript", "-e", _REMIND, title, *map(str, (when.year, when.month, when.day, secs))
        )
    except RuntimeError as e:
        if "-1743" in str(e):  # TCC: Automation for Reminders denied
            raise RuntimeError(
                "no permission to use Reminders: System Settings → Privacy & Security → Automation"
            ) from None
        raise
    return f"reminder '{title}' set for {when:%A} {when.isoformat(timespec='minutes')}"


def _reminder_done(args: dict, result: str = "") -> str:
    when = datetime.fromisoformat(re.search(r"\d{4}-\d\d-\d\dT\d\d:\d\d", result)[0])
    return f"{spoken_when(when, datetime.now())} '{args.get('title', '')}' याद दिला दूँगा।"


# --- Merge PDFs (task 2, D-037): only files the user chose, never overwrite -------------


def _natural(name: str) -> list:
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", name)]


def pdf_order(paths: list) -> list[Path]:
    """The PDFs among the chosen files, in natural name order ("2.pdf" before "10.pdf"):
    Finder's selection order is not the click order, so we sort and say the order back."""
    pdfs = [Path(str(p)) for p in paths if str(p).lower().endswith(".pdf")]
    return sorted(pdfs, key=lambda f: _natural(f.name))


def _free_name(folder: Path, stem: str = "merged") -> Path:
    out, n = folder / f"{stem}.pdf", 2
    while out.exists():
        out, n = folder / f"{stem} {n}.pdf", n + 1
    return out


def _merge(files: list[Path], out: Path) -> int:
    from Foundation import NSURL
    from Quartz import PDFDocument

    merged = PDFDocument.alloc().init()
    for f in files:
        doc = PDFDocument.alloc().initWithURL_(NSURL.fileURLWithPath_(str(f)))
        if doc is None:
            raise RuntimeError(f"can't read {f.name} as a PDF")
        if doc.isLocked():  # never ask for a password: hand it back to the human
            raise RuntimeError(f"{f.name} is password-protected")
        for i in range(doc.pageCount()):
            merged.insertPage_atIndex_(doc.pageAtIndex_(i).copy(), merged.pageCount())
    if not merged.writeToFile_(str(out)):
        raise RuntimeError(f"couldn't write {out.name}")
    return merged.pageCount()


async def merge_pdfs(args: dict) -> str:
    files = pdf_order(_as_posix_files(args.get("paths") or []))
    if len(files) < 2:
        raise RuntimeError("select at least 2 PDFs in Finder (non-PDF files are skipped)")
    out = _free_name(files[0].parent)
    pages = await asyncio.to_thread(_merge, files, out)
    order = ", ".join(f.name for f in files)
    return (
        f"merged {len(files)} PDFs ({order}) into '{out.name}', {pages} pages, originals untouched"
    )


def _merge_done(args: dict, result: str = "") -> str:
    m = re.search(r"into '([^']+)'", result)
    out = Path(m[1]).stem if m else "merged"
    names = [f.stem for f in pdf_order(args.get("paths") or [])]
    if len(names) <= 3:
        what = ", फिर ".join(f"'{n}'" for n in names)
        return f"{what} जोड़ के '{out}' बना दी, उसी folder में।"
    return f"{len(names)} PDFs नाम के order में जोड़ के '{out}' बना दी, उसी folder में।"


def default_tools() -> list[Tool]:
    # Descriptions are sent on every request (tokens, Groq TPM): keep them short.
    only_asked = "Only when the user asks you to do it, not when they ask about it."
    return [
        Tool(
            "open_app", "reversible",
            f"Open or switch to a Mac app. {only_asked}",
            {"name": {"type": "string", "description": "app name as said, e.g. 'VS Code'"}},
            open_app, required=["name"],
            said_done=lambda a, r: f"{r.removeprefix('opened ')} खोल दिया।",
        ),
        Tool(
            "quit_app", "reversible",
            f"Quit (close) a Mac app. {only_asked}",
            {"name": {"type": "string"}},
            quit_app, required=["name"],
            said_done=lambda a, r: f"{r.removeprefix('quit ')} बंद कर दिया।",
        ),
        Tool(
            "open_url", "reversible",
            f"Open a website by its name or address in Chrome, e.g. 'github खोलो'. {only_asked}",
            {"url": {"type": "string", "description": "e.g. 'github.com'"}},
            open_url, required=["url"], said_done=lambda a, r: "Chrome में खोल दिया।",
        ),
        Tool(
            "web_search", "reversible",
            f"Search Google in Chrome for a topic or question. {only_asked}",
            {"query": {"type": "string"}},
            web_search, required=["query"],
            said_done=lambda a, r: f"'{a.get('query', '')}' Google पे search कर दिया।",
        ),
        Tool(
            "trash_files", "consequential",
            "Move the files the user selected in Finder or points at to the Trash. Leave paths "
            f"out: the app finds them and asks the user. {only_asked}",
            {"paths": {"type": "array", "items": {"type": "string"}}},
            trash_files, readback=_trash_readback, files_arg="paths", said_done=_trash_done,
        ),
        Tool(
            "add_reminder", "reversible",
            "Set a reminder in the Reminders app (याद दिलाना). Give day + time, or in_minutes. "
            f"If no time was said, ask first. {only_asked}",
            {
                "title": {"type": "string", "description": "what to remind, short, as said"},
                "day": {"type": "string", "description": "today | tomorrow | day after "
                        "tomorrow | a weekday (friday) | day of month (15) | YYYY-MM-DD"},
                "time": {"type": "string", "description": "24-hour HH:MM, e.g. शाम 5 → 17:00"},
                "in_minutes": {"type": "integer", "description": "for '10 मिनट बाद'"},
            },
            add_reminder, required=["title"], said_done=_reminder_done,
        ),
        Tool(
            "merge_pdfs", "reversible",
            "Merge the PDFs the user selected in Finder or points at into one new PDF next to "
            f"them. Leave paths out: the app finds them. {only_asked}",
            {"paths": {"type": "array", "items": {"type": "string"}}},
            merge_pdfs, files_arg="paths", said_done=_merge_done,
        ),
    ]  # fmt: skip
