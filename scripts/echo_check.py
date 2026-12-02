"""A/B test for echo cancellation: how much of the bot's voice leaks into the mic?

Plays the same TTS clip twice while recording the mic:
  A) raw PyAudio/PortAudio streams (what "pyaudio" transport does)  → no AEC
  B) one AVAudioEngine with voice processing (our "vpio" transport) → Apple AEC
Stay SILENT and wear your earphones as you normally would.

Run: uv run python scripts/echo_check.py
"""

import time
import wave
from pathlib import Path

import AVFoundation as AV
import numpy as np
import sounddevice as sd

CLIP = Path("logs/smoke_tts.wav")  # Cartesia Hindi sample from the Day 1 smoke test
RATE = 24_000


def dbfs(x: np.ndarray) -> float:
    return float(20 * np.log10(np.sqrt(np.mean(x**2)) + 1e-9))


def load_clip() -> np.ndarray:
    with wave.open(str(CLIP)) as w:
        assert w.getframerate() == RATE and w.getnchannels() == 1
        return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768


def raw_path(clip: np.ndarray) -> tuple[float, float]:
    floor = sd.rec(RATE, samplerate=RATE, channels=1, dtype="float32")
    sd.wait()
    rec = sd.playrec(clip, RATE, channels=1, dtype="float32")
    sd.wait()
    return dbfs(floor[:, 0]), dbfs(rec[int(0.15 * RATE) :, 0])  # skip stream start-up


def vpio_path(clip: np.ndarray) -> tuple[float, float]:
    eng = AV.AVAudioEngine.alloc().init()
    mixer = eng.mainMixerNode()  # before voice processing, or start fails with -10875 (C-005)
    inp = eng.inputNode()
    inp.setVoiceProcessingEnabled_error_(True, None)
    inp.setVoiceProcessingAGCEnabled_(False)  # no auto-gain, so levels are comparable to A
    player = AV.AVAudioPlayerNode.alloc().init()
    eng.attachNode_(player)
    fmt = AV.AVAudioFormat.alloc().initWithCommonFormat_sampleRate_channels_interleaved_(
        AV.AVAudioPCMFormatFloat32, RATE, 1, False
    )
    eng.connect_to_format_(player, mixer, fmt)
    chunks: list[np.ndarray] = []

    def tap(buf, _when):
        n = buf.frameLength()
        chunks.append(np.frombuffer(buf.floatChannelData()[0].as_buffer(n), np.float32).copy())

    inp.installTapOnBus_bufferSize_format_block_(0, 4800, inp.outputFormatForBus_(0), tap)
    eng.prepare()
    eng.startAndReturnError_(None)
    time.sleep(1.5)  # let AEC settle, and measure the floor
    floor = np.concatenate(chunks[-5:]) if chunks else np.zeros(1)
    chunks.clear()
    buf = AV.AVAudioPCMBuffer.alloc().initWithPCMFormat_frameCapacity_(fmt, len(clip))
    buf.setFrameLength_(len(clip))
    np.frombuffer(buf.floatChannelData()[0].as_buffer(len(clip)), np.float32)[:] = clip
    player.scheduleBuffer_completionHandler_(buf, None)
    player.play()
    time.sleep(len(clip) / RATE + 0.3)
    eng.stop()
    inp.removeTapOnBus_(0)
    rec = np.concatenate(chunks)[int(0.15 * 48_000) :]
    return dbfs(floor), dbfs(rec)


if __name__ == "__main__":
    clip = load_clip()
    print(f"Stay silent. Playing a {len(clip) / RATE:.1f} s clip twice…\n")
    a_floor, a_echo = raw_path(clip)
    time.sleep(0.5)
    b_floor, b_echo = vpio_path(clip)
    print(f"A raw PyAudio : floor {a_floor:6.1f} dBFS | mic while bot talks {a_echo:6.1f} dBFS")
    print(f"B VPIO (AEC)  : floor {b_floor:6.1f} dBFS | mic while bot talks {b_echo:6.1f} dBFS")
    print(f"\nEcho above floor: raw {a_echo - a_floor:+.1f} dB → VPIO {b_echo - b_floor:+.1f} dB")
    print(f"AEC removed ≈ {a_echo - b_echo:.1f} dB of bot voice from the mic")
