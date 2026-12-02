"""Lab 01b: measure the real round-trip latency: output buffer → air → input buffer.

Plays 6 chirps in one duplex stream while recording, then finds each chirp in the recording
(cross-correlation). Does 3 streams with big ("high") and small ("low") buffers.

Headphones: press the earcup against the headset mic.
Run: uv run python labs/01_roundtrip.py              (headset)
     uv run python labs/01_roundtrip.py --speakers   (MacBook speakers + MacBook mic)
"""

import sys
import wave
from pathlib import Path

import numpy as np
import sounddevice as sd

RATE = 48_000  # Mac audio hardware runs at 48 kHz; matching it avoids hidden resampling
SPEAKERS = "--speakers" in sys.argv
DEVICE = ("MacBook Air Microphone", "MacBook Air Speakers") if SPEAKERS else (None, None)

# 30 ms sweep 1 → 8 kHz. Longer and louder = more energy = a sharper correlation peak.
CHIRP_S, GAP_S, N_CHIRPS = 0.030, 0.25, 6
t = np.arange(int(RATE * CHIRP_S)) / RATE
k = (8000 - 1000) / CHIRP_S
chirp = (0.8 * np.sin(2 * np.pi * (1000 * t + k * t**2 / 2))).astype(np.float32)
starts = [int(RATE * (0.1 + i * GAP_S)) for i in range(N_CHIRPS)]
signal = np.zeros(int(RATE * (0.1 + N_CHIRPS * GAP_S + 0.3)), dtype=np.float32)
for s in starts:
    signal[s : s + len(chirp)] = chirp
MAX_LAG = int(RATE * 0.240)  # physics bound: search only 0–240 ms AFTER each chirp was played


def measure(mode: str) -> tuple[np.ndarray, list[float]]:
    rec = sd.playrec(signal, RATE, channels=1, dtype="float32", device=DEVICE, latency=mode)
    sd.wait()  # playrec returns at once; the array is only complete after wait()
    x = rec[:, 0]
    corr = np.correlate(x, chirp, mode="valid")
    # Normalized cross-correlation: divide by each 30 ms slice's energy, so a loud bump or
    # handling noise can't win on volume. 1.0 = perfect chirp *shape*, however quiet.
    local = np.sqrt(np.convolve(x**2, np.ones(len(chirp)), mode="valid"))
    ncc = np.abs(corr) / (local * np.linalg.norm(chirp) + 1e-9)
    lags = []
    for s in starts:
        win = ncc[s : s + MAX_LAG]
        p = int(np.argmax(win))
        if win[p] > 0.5:  # at least a 50% shape match
            lags.append(p / RATE * 1000)
    return rec[:, 0], lags


ins = sd.query_devices(DEVICE[0] if SPEAKERS else sd.default.device[0])
outs = sd.query_devices(DEVICE[1] if SPEAKERS else sd.default.device[1])
print(f"in: {ins['name']}  |  out: {outs['name']}")
Path("labs/out").mkdir(parents=True, exist_ok=True)

for mode in ("high", "low"):
    claim = (ins[f"default_{mode}_input_latency"] + outs[f"default_{mode}_output_latency"]) * 1000
    print(f"\n{mode} buffers (PortAudio claims ≈ {claim:.1f} ms, buffers only):")
    every = []
    for run in range(3):
        rec, lags = measure(mode)
        every += lags
        spread = f"spread {max(lags) - min(lags):.1f} ms" if lags else "no chirp heard"
        found = [round(x, 1) for x in lags]
        print(f"  stream {run + 1}: {len(lags)}/{N_CHIRPS} chirps  {found}  {spread}")
    if every:
        print(f"  → measured median {np.median(every):.1f} ms")
    with wave.open(f"labs/out/01_roundtrip_{mode}.wav", "wb") as f:  # last stream, for inspection
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes((np.clip(rec, -1, 1) * 32767).astype(np.int16).tobytes())
