"""TurnCapture: one clip per VAD segment, with pre-roll, tail and the live transcript."""

import asyncio
import json
import wave

from pipecat.frames.frames import (
    InputAudioRawFrame,
    TranscriptionFrame,
    VADUserStartedSpeakingFrame,
    VADUserStoppedSpeakingFrame,
)
from pipecat.tests.utils import SleepFrame, run_test

from bumblebee.pipeline.turn_capture import TurnCapture

RATE = 16_000
CHUNK = 640  # 20 ms of 16-bit mono


def audio(ms: int) -> list:
    """Audio chunks, then a pause: VAD frames are system frames and would otherwise jump
    ahead of audio still queued in the test harness (live, VAD fires in step with audio)."""
    chunk = b"\x01\x00" * (CHUNK // 2)
    return [
        *(
            InputAudioRawFrame(audio=chunk, sample_rate=RATE, num_channels=1)
            for _ in range(ms // 20)
        ),
        SleepFrame(0.01),
    ]


def test_clip_has_pre_roll_speech_and_tail(tmp_path):
    cap = TurnCapture(tmp_path, pre_roll_secs=0.4, tail_secs=0.1, min_secs=0.4)
    frames = [
        *audio(1000),  # silence before: only the last 400 ms is kept
        VADUserStartedSpeakingFrame(),
        *audio(600),  # speech
        VADUserStoppedSpeakingFrame(),
        *audio(300),  # 100 ms tail, then the clip closes
        TranscriptionFrame(text="Chrome खोलो", user_id="", timestamp=""),
        VADUserStartedSpeakingFrame(),
        *audio(100),  # a 0.1 s blip + pre-roll: under min_secs? no, 0.4 + 0.1 = 0.5 s
        VADUserStoppedSpeakingFrame(),
        *audio(200),
    ]
    asyncio.run(run_test(cap, frames_to_send=frames))
    manifest = [json.loads(line) for line in (tmp_path / "manifest.jsonl").read_text().splitlines()]
    assert manifest[0] == {"clip": "001.wav", "secs": 1.1, "live": "Chrome खोलो"}  # 0.4+0.6+0.1
    with wave.open(str(tmp_path / "001.wav")) as f:
        assert f.getframerate() == RATE and f.getnframes() == int(1.1 * RATE)
    assert len(manifest) == 2 and "live" not in manifest[1]


def test_short_blip_is_dropped(tmp_path):
    cap = TurnCapture(tmp_path, pre_roll_secs=0.0, tail_secs=0.0, min_secs=0.4)
    frames = [VADUserStartedSpeakingFrame(), *audio(100), VADUserStoppedSpeakingFrame(), *audio(40)]
    asyncio.run(run_test(cap, frames_to_send=frames))
    assert not (tmp_path / "manifest.jsonl").exists()
