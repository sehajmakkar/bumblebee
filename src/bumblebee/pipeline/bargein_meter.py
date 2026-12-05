"""Barge-in latency (Phase 1 target: ≤ 200 ms, CLAUDE.md "Latency").

Measured: VAD says "user started speaking" while the bot is talking  →  the VPIO player is
flushed (player.stop(): every queued buffer dropped, the speaker goes silent).

Both timestamps come from the pipeline clock: the observer gets each frame's push time, and
the output transport stamps the flush with the same clock. Observers run on their own queue,
so a flush can be reported before the observer has seen the VAD frame; rows are paired lazily.

From your actual first sound, add VAD start_secs (0.2 s) and the tap block (≤ 100 ms, ~50 on
average, C-004). Both are logged as `from_onset_ms` (an estimate) next to the measured number.

With the backchannel pause (D-026) the speaker goes silent at the PAUSE, so that's the flush
time; a pause that resumed (backchannel, noise) is logged with `resumed: true`, not as a barge-in.

A barge-in whose turn produced no words (empty transcript) is a likely false barge-in: noise,
a cough, or echo. Those are logged with `words: false`.
"""

import json
from pathlib import Path

from loguru import logger
from pipecat.frames.frames import (
    BotStartedSpeakingFrame,
    BotStoppedSpeakingFrame,
    TranscriptionFrame,
    UserStoppedSpeakingFrame,
    VADUserStartedSpeakingFrame,
)
from pipecat.observers.base_observer import BaseObserver, FramePushed
from pipecat.processors.frame_processor import FrameDirection

TAP_AVG_MS = 50  # VPIO tap delivers 100 ms blocks (C-004): ~50 ms late on average


class BargeInMeter(BaseObserver):
    def __init__(self, path: Path, run_id: str, vad_start_secs: float, **kwargs):
        super().__init__(**kwargs)
        self._path, self._run = path, run_id
        self._onset_ms = vad_start_secs * 1000 + TAP_AVG_MS
        self._bot_speaking = False
        self._flushes: list[int] = []  # pipeline-clock ns of each player flush
        self._pending: dict | None = None  # barge-in waiting for its turn's transcript

    def flushed(self, ts_ns: int):
        """Called by the output transport right after it silences the speaker."""
        self._flushes.append(ts_ns)

    def resumed(self):
        """The output transport resumed a paused reply: the 'barge-in' was a backchannel."""
        if self._pending:
            self._pending["resumed"] = True

    async def on_push_frame(self, data: FramePushed):
        # VADProcessor broadcasts each VAD frame as two instances (upstream + downstream);
        # counting both logged a fake "None, no words" row before every real barge-in.
        if not data.first_push or data.direction != FrameDirection.DOWNSTREAM:
            return
        f = data.frame
        if isinstance(f, BotStartedSpeakingFrame):
            self._bot_speaking = True
        elif isinstance(f, BotStoppedSpeakingFrame):
            self._bot_speaking = False
        elif isinstance(f, VADUserStartedSpeakingFrame):
            self._finish()  # a new turn: close the previous barge-in, words or not
            if self._bot_speaking:
                self._pending = {"vad_ns": data.timestamp, "heard": []}
        elif isinstance(f, TranscriptionFrame) and self._pending and f.text.strip():
            self._pending["heard"].append(f.text.strip())
        elif isinstance(f, UserStoppedSpeakingFrame):
            self._finish()

    async def cleanup(self):
        self._finish()
        await super().cleanup()

    def _finish(self):
        p, self._pending = self._pending, None
        if not p:
            return
        flush = next((t for t in self._flushes if t >= p["vad_ns"]), None)
        self._flushes = [t for t in self._flushes if t > (flush or p["vad_ns"])]
        ms = None if flush is None else (flush - p["vad_ns"]) / 1e6
        row = {
            "run": self._run,
            "measured_ms": None if ms is None else round(ms, 1),  # VAD start → speaker flush
            "from_onset_ms": None if ms is None else round(ms + self._onset_ms, 1),  # estimate
            "words": bool(p["heard"]),
            "heard": " ".join(p["heard"]),
            "resumed": p.get("resumed", False),
        }
        tag = "" if row["words"] else " (no words: likely false barge-in)"
        if row["resumed"]:
            tag = " (paused, then resumed: backchannel/noise, not a barge-in)"
        logger.info(f"✋ barge-in: {row['measured_ms']} ms VAD→silence{tag}")
        self._path.parent.mkdir(exist_ok=True)
        with self._path.open("a") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
