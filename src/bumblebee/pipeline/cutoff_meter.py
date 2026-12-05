"""Count likely cut-offs: you start talking again right after the bot decided you were done.

Endpointing has two failure modes. Waiting too long shows up in the latency breakdown. Ending
too early (cutting you off) shows up nowhere unless we look for it. The tell: a new user turn
starts within `window_secs` of the last one ending. People don't fire a new thought 0.3 s
after finishing one; they were pausing mid-thought. Dec 6 02:32, counted by hand: ~10 in 30
turns, all resumed 0.03–0.9 s after the turn closed.

Proxy, not ground truth: a deliberate quick follow-up ("और?") also counts. `bot_spoke` says
whether the bot had already started talking: if not, the cut-off was silent (its unheard
reply is dropped and your two halves merge, reply_history.py); if so, you heard it jump in.
Logged to logs/cutoffs.jsonl; latency_report.py prints both counts.
"""

import asyncio
import json
import time
from pathlib import Path

from loguru import logger
from pipecat.frames.frames import BotStartedSpeakingFrame
from pipecat.observers.base_observer import BaseObserver, FramePushed


class CutoffMeter(BaseObserver):
    def __init__(self, path: Path, run: str, window_secs: float = 1.5, **kwargs):
        super().__init__(**kwargs)
        self._path, self._run, self._window = path, run, window_secs
        self._stopped_at: float | None = None
        self._closed_on = ""
        self._bot_spoke = False
        self.turns = 0
        self.cutoffs = 0

    async def on_push_frame(self, data: FramePushed):
        if isinstance(data.frame, BotStartedSpeakingFrame):
            self._bot_spoke = True

    def turn_stopped(self, text: str | None):
        self.turns += 1
        self._stopped_at, self._closed_on = time.monotonic(), (text or "").strip()
        self._bot_spoke = False

    async def turn_started(self):
        if self._stopped_at is None:
            return
        gap = time.monotonic() - self._stopped_at
        self._stopped_at = None
        if gap > self._window:
            return
        self.cutoffs += 1
        when = "after the bot started talking" if self._bot_spoke else "before the bot spoke"
        logger.info(f"✂️ resumed {gap:.2f}s after the turn ended, {when}: {self._closed_on!r}")
        row = {
            "run": self._run,
            "gap_s": round(gap, 3),
            "bot_spoke": self._bot_spoke,
            "closed_on": self._closed_on,
        }
        await asyncio.to_thread(self._append, json.dumps(row, ensure_ascii=False) + "\n")

    def _append(self, line: str):
        self._path.parent.mkdir(exist_ok=True)
        with self._path.open("a") as f:
            f.write(line)
