# 19 · Echo cancellation (AEC)
*Taught: Day 1 (moved up from Day 9) · Code: `src/bumblebee/transports/vpio.py`, `scripts/echo_check.py`, `pipeline/echo_guard.py`*

## In my words
> TODO (you): 2–4 lines, as if explaining it to an interviewer. (`/wrap` will ask you.)

## Explanation
The bot's voice leaks from the speaker or earphones back into the mic. VAD hears human speech, interrupts the bot, and STT transcribes the bot's own words, so it answers itself. **Acoustic echo cancellation** subtracts the echo using the **reference signal**: exactly what was played.

## Under the hood
- An adaptive filter (NLMS / frequency-domain) learns the echo path speaker → room → mic, predicts the echo and subtracts it. **Double-talk detection** freezes learning while both people talk. Residual echo suppression cleans the rest.
- It must run **where playback and capture both live**, with sample-aligned clocks.
- WebRTC "solves" echo only because the browser's audio engine (AEC3) owns playback and capture. **Apple VPIO** does the same natively (FaceTime).
- Layers in production: **AEC → interruption policy (min words, ML) → backchannel handling.** A text-level echo guard is a backstop, not the defence.

## In Bumblebee
One AVAudioEngine owns mic + speaker with voice processing on. **Init-order gotcha:** create `mainMixerNode` *before* enabling VP, or start fails with −10875 (C-005). AGC off (C-006). Self-test falls back to PyAudio + echo guard.

## Interview questions
**Q:** Why can't you fix echo with text matching? **A:** It's slow (waits for STT) and ambiguous: `रुको` (user) and `रुके` (bot) share the skeleton `rk`. Signal-level AEC has the reference waveform.
**Q:** How does a browser cancel echo in a WebRTC call? **A:** It plays the remote audio itself, so it has the reference, and runs AEC3 between playback and capture.

## Gotchas
- Pipecat has no AEC; it relies on the client (WebRTC) or the OS.
- AVAudioEngine taps deliver 100 ms blocks (C-004).
