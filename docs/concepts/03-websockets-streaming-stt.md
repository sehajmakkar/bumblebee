# 03 · WebSockets vs WebRTC, streaming vs batch, partial vs final transcripts
*Taught: Day 1 · Code: `src/bumblebee/providers.py` (Sarvam/Deepgram STT), Pipecat STT services*

## In my words
> TODO (you): 2–4 lines, as if explaining it to an interviewer. (`/wrap` will ask you.)

## Explanation
**Batch STT** waits until you finish, uploads everything, then transcribes: 1–3 s *after* you stop. **Streaming STT** sends 20 ms chunks while you talk over a persistent connection, so at the end only the tail needs finalising (~100–300 ms). That's what makes sub-second voice agents possible.

## Under the hood
| | HTTP | WebSocket | WebRTC |
|---|---|---|---|
| Shape | request → response | one upgraded TCP connection, **two-way** messages | media over **UDP** (SRTP) |
| Lost packet | — | **head-of-line blocking** (everything waits) | skipped + concealed |
| Extras | — | none | Opus, jitter buffer, congestion control, **client AEC/NS/AGC** |
| Use for | key checks, batch | **bot ↔ providers** (datacenter links) | **user device ↔ server over the internet** |

- **Partial (interim)** transcripts are fast but change ("yeh air" → "yeh error"). **Final** transcripts are locked. Use partials for early signals (barge-in, turn prediction) and finals for the LLM.
- Code-switching is hard: each word needs a language *and* a script, with little future context.
- **Phone calls:** PSTN → telephony provider (Twilio/Exotel/Plivo) → your bot via WebSocket media streams (8 kHz μ-law) or SIP/RTP. Echo is mostly handled by the handset and carrier.

## Numbers to remember
- Cold HTTPS (DNS + TCP + TLS): **558–1236 ms** on my key checks. Pay it once, keep the connection open.
- Sarvam STT final after VAD stop: **~130–190 ms p50** live.

## In Bumblebee
Local audio (no network) → Sarvam STT over **WebSocket** (`saaras:v4`, **codemix**: Hindi in Devanagari, English stays Latin) → Groq LLM over HTTPS streaming → Cartesia TTS over WebSocket. No WebRTC: user and bot share a machine.

## Interview questions
**Q:** Why do LiveKit/Daily use WebRTC, not WebSockets? **A:** UDP avoids head-of-line blocking on lossy networks; you get a jitter buffer, Opus, and the client's echo cancellation for free.
**Q:** Partial vs final: which goes to the LLM? **A:** Final. Partials drive fast signals like barge-in and turn prediction.

## Gotchas
- "Transcribe" mode wrote `error` as `एरर` (English in Devanagari); codemix keeps it Latin.
- A dead network link blocks the STT stage, and with it everything upstream (C-007).
