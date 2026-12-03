"""Global hotkey (⌃⌥Space by default) that toggles the mic from anywhere on the Mac.

How it works: pynput installs a CGEventTap (a system-wide keyboard hook) on its own thread.
The callback hops onto the asyncio loop with call_soon_threadsafe (Lesson 02), which is the
only safe way to touch the pipeline from another thread.

macOS only delivers key events to apps the user granted **Input Monitoring** (TCC), and it
grants it to the app that launched Python (your terminal), not to Python itself.
"""

import asyncio
import subprocess

import Quartz
from loguru import logger
from pynput import keyboard

CHIME_ON = "/System/Library/Sounds/Pop.aiff"
CHIME_OFF = "/System/Library/Sounds/Tink.aiff"


def has_input_monitoring(ask: bool = True) -> bool:
    """True if this process may listen to key events. ask=True shows the system prompt once."""
    if Quartz.CGPreflightListenEventAccess():
        return True
    if ask:
        Quartz.CGRequestListenEventAccess()
    return False


def chime(path: str):
    subprocess.Popen(["afplay", "-v", "0.4", path])  # fire and forget, never blocks the loop


class Hotkey:
    def __init__(self, combo: str, on_press, loop: asyncio.AbstractEventLoop):
        self._combo = combo
        self._on_press = on_press  # async callable, runs on the event loop
        self._loop = loop
        self._listener: keyboard.GlobalHotKeys | None = None

    def start(self):
        def fire():  # pynput's thread
            self._loop.call_soon_threadsafe(lambda: asyncio.ensure_future(self._on_press()))

        self._listener = keyboard.GlobalHotKeys({self._combo: fire})
        self._listener.daemon = True
        self._listener.start()

    def stop(self):
        if self._listener:
            self._listener.stop()


def pretty(combo: str) -> str:
    return (
        combo.replace("<ctrl>", "⌃")
        .replace("<alt>", "⌥")
        .replace("<cmd>", "⌘")
        .replace("<shift>", "⇧")
        .replace("<space>", "Space")
        .replace("+", "")
    )


async def setup_hotkey(gate, cfg: dict) -> Hotkey | None:
    """Start the listener, or fall back to always-listening if permission is missing."""
    if not cfg["enabled"]:
        await gate.set_muted(False)
        return None
    if not has_input_monitoring():
        logger.warning(
            "⌨️ Hotkey off: grant Input Monitoring to your terminal app (System Settings → "
            "Privacy & Security → Input Monitoring), then restart it. Mic stays ON meanwhile."
        )
        await gate.set_muted(False)
        return None

    async def toggle():
        await gate.toggle()
        if cfg["chime"]:
            chime(CHIME_OFF if gate.muted else CHIME_ON)

    hk = Hotkey(cfg["toggle"], toggle, asyncio.get_running_loop())
    hk.start()
    logger.info(f"⌨️ Hotkey {pretty(cfg['toggle'])} toggles the mic")
    return hk
