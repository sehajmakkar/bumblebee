# 01 · Audio basics: PCM, sample rate, bit depth, channels, frames
*Taught: Day 1 · Code: `labs/01_pcm.py`, `labs/01_roundtrip.py`, `src/bumblebee/transports/vpio.py`*

## In my words
> TODO (you): 2–4 lines, as if explaining it to an interviewer. (`/wrap` will ask you.)

## Explanation
Sound is air pressure changing over time. A mic turns it into a voltage, and an ADC **samples** that voltage thousands of times a second and stores each sample as an integer. That stream of integers is **PCM**: uncompressed, no header, just numbers. Every voice agent moves PCM around: into STT, out of TTS, through buffers.

## Under the hood
- **Sample rate** = samples per second. You can only capture frequencies up to rate ÷ 2 (Nyquist). Speech lives below ~8 kHz, so STT uses **16 kHz**. TTS often outputs **24 kHz**. Mac hardware runs at **48 kHz**.
- **Bit depth** = bits per sample. **int16** gives 96 dB of range (~6 dB per bit). float32 (−1…1) is used for maths.
- **Channels:** mono for speech. Stereo interleaves L R L R.
- **Three meanings of "frame":** one sample-instant; a **chunk** sent at once (20 ms = 320 samples); a Pipecat frame object.
- **Every buffer is latency:** an output buffer of N ms adds N ms. Round trip = output buffer + DAC + air + ADC + input buffer.
- **Loudness:** RMS → dBFS = 20·log₁₀(rms). 0 dBFS = max (clipping). A quiet room is about −55, speech about −30 to −20.

## Numbers to remember
- 16 kHz × 2 B × 1 ch = **32 KB/s**; a **20 ms chunk = 320 samples = 640 bytes**, 50 chunks/s.
- WAV = 44-byte header + the same PCM bytes (96,000 → 96,044 for 3 s).
- My Mac: round trip **18 ms** (low buffers) vs **72 ms** (high); the driver *claimed* 7 / 26 ms.
- A freshly opened mic gives ~11 ms of exact zeros, so keep the stream open.

## In Bumblebee
Mic at 48 kHz → resampled to 16 kHz for STT/VAD. TTS 24 kHz → player. VPIO taps arrive in 100 ms blocks (C-004), which shows up as latency.

## Interview questions
**Q:** Why 16 kHz for STT and not 44.1 kHz? **A:** Speech energy is below 8 kHz, so 16 kHz captures it (Nyquist) at a third of the bandwidth and compute.
**Q:** How would you measure real audio latency? **A:** Play a known chirp while recording, cross-correlate (normalized) to find it, and repeat inside one stream to separate jitter from detector noise. Don't trust driver numbers.

## Gotchas
- Driver-reported latency excludes the converter, driver safety buffers and air: real was ~2.6× higher.
- A negative latency is a bug in the ruler (C-001). Raw correlation rewards loudness; normalize it.
