"""Lab 01a: recorded audio is just a numpy array of int16 numbers (PCM).

Run: uv run python labs/01_pcm.py
"""

import wave
from pathlib import Path

import numpy as np
import sounddevice as sd

RATE, CHANNELS, SECONDS = 16_000, 1, 3  # what STT models want: 16 kHz, mono, int16

print(f"Recording {SECONDS}s... bolo: 'haan toh... matlab... yeh error kya hai?'")
audio = sd.rec(SECONDS * RATE, samplerate=RATE, channels=CHANNELS, dtype="int16")
sd.wait()  # rec() returns instantly; PortAudio's audio thread fills the array in the background

expected = RATE * 2 * CHANNELS * SECONDS  # samples/s × bytes/sample × channels × seconds
print(f"shape={audio.shape} dtype={audio.dtype} bytes={audio.nbytes:,} (math says {expected:,})")
print("first 10 samples:", audio[:10, 0].tolist())
print("first 20 raw bytes:", audio.tobytes()[:20].hex(" "))  # int16 = 2 bytes, little-endian

# Loudness per 20 ms chunk. RMS = average energy. dBFS = decibels relative to full scale (0 = max).
CHUNK = RATE * 20 // 1000  # 320 samples = 640 bytes = the classic voice chunk
x = audio[:, 0].astype(np.float32) / 32768  # int16 → float in [-1, 1)
for i in range(0, len(x) - CHUNK, CHUNK * 5):  # print every 5th chunk = every 100 ms
    rms = np.sqrt(np.mean(x[i : i + CHUNK] ** 2))
    db = 20 * np.log10(rms + 1e-9)
    print(f"{i / RATE:5.2f}s {db:6.1f} dBFS " + "#" * max(0, int((db + 60) / 2)))

out = Path("labs/out")
out.mkdir(parents=True, exist_ok=True)
with wave.open(str(out / "01_me.wav"), "wb") as f:  # WAV = 44-byte header + the exact same bytes
    f.setnchannels(CHANNELS)
    f.setsampwidth(2)
    f.setframerate(RATE)
    f.writeframes(audio.tobytes())
print(f"saved {out / '01_me.wav'}  ({(out / '01_me.wav').stat().st_size:,} bytes)")

print("Playing back...")
sd.play(audio, RATE)
sd.wait()
