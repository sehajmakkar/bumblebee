"""BargeInMeter pairing math: a wrong pairing would silently report a fake barge-in latency."""

import asyncio
import json

from pipecat.frames.frames import (
    BotStartedSpeakingFrame,
    TranscriptionFrame,
    UserStoppedSpeakingFrame,
    VADUserStartedSpeakingFrame,
)
from pipecat.observers.base_observer import FramePushed
from pipecat.processors.frame_processor import FrameDirection

from bumblebee.pipeline.bargein_meter import BargeInMeter

MS = 1_000_000


def push(meter, frame, t_ms):
    data = FramePushed(None, None, frame, FrameDirection.DOWNSTREAM, int(t_ms * MS))
    asyncio.run(meter.on_push_frame(data))


def rows(tmp_path):
    return [json.loads(line) for line in (tmp_path / "b.jsonl").read_text().splitlines()]


def meter(tmp_path):
    return BargeInMeter(tmp_path / "b.jsonl", "run", vad_start_secs=0.2)


def test_barge_in_measured_vad_to_flush(tmp_path):
    m = meter(tmp_path)
    push(m, BotStartedSpeakingFrame(), 0)
    m.flushed(1150 * MS)  # the transport can report the flush before the observer sees VAD
    push(m, VADUserStartedSpeakingFrame(), 1000)
    push(m, TranscriptionFrame("रुको", "u", "t"), 1600)
    push(m, UserStoppedSpeakingFrame(), 1700)
    [r] = rows(tmp_path)
    assert r["measured_ms"] == 150.0
    assert r["from_onset_ms"] == 150.0 + 200 + 50
    assert r["words"] and r["heard"] == "रुको"


def test_no_words_flagged_as_likely_false(tmp_path):
    m = meter(tmp_path)
    push(m, BotStartedSpeakingFrame(), 0)
    push(m, VADUserStartedSpeakingFrame(), 500)
    m.flushed(503 * MS)
    push(m, VADUserStartedSpeakingFrame(), 4000)  # next turn closes the wordless one
    [r] = rows(tmp_path)
    assert r["measured_ms"] == 3.0 and not r["words"]


def test_speech_while_bot_silent_is_not_a_barge_in(tmp_path):
    m = meter(tmp_path)
    push(m, VADUserStartedSpeakingFrame(), 500)
    push(m, UserStoppedSpeakingFrame(), 900)
    assert not (tmp_path / "b.jsonl").exists()


def test_broadcast_upstream_copy_ignored(tmp_path):
    """VADProcessor broadcasts VAD frames up and down: the upstream copy must not open a row."""
    m = meter(tmp_path)
    push(m, BotStartedSpeakingFrame(), 0)
    up = FramePushed(None, None, VADUserStartedSpeakingFrame(), FrameDirection.UPSTREAM, 1000 * MS)
    asyncio.run(m.on_push_frame(up))
    push(m, VADUserStartedSpeakingFrame(), 1000)
    m.flushed(1004 * MS)
    push(m, TranscriptionFrame("रुको", "u", "t"), 1600)
    push(m, UserStoppedSpeakingFrame(), 1700)
    [r] = rows(tmp_path)
    assert r["measured_ms"] == 4.0 and r["words"]
