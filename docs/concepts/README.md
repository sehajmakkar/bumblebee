# Concept notes

One file per concept: `NN-slug.md`, made from `_template.md`. Revise these before interviews.
Each concept gets a crash lesson right before the code that uses it (see learning mode in CLAUDE.md), and **every crash lesson is saved here**: a new note, or a dated section in the concept it extends. = it also gets a standalone lab.

| # | Concept | Day | Status |
|---|---|---|---|
| 01 | Audio basics: PCM, sample rate, bit depth, mono/stereo, frames/chunks | 1 · Dec 2 | 📝 notes written · your words pending |
| 02 | Python asyncio: event loop, tasks, queues, cancellation | 1 · Dec 2 | 📝 notes written · your words pending |
| 03 | WebSockets vs WebRTC, streaming vs batch, STT partial vs final | 1 · Dec 2 | 📝 notes written · your words pending |
| 04 | LLM streaming: TTFT, tokens/sec | 2 · Dec 3 | 📝 notes written · your words pending |
| 05 | TTS: text → acoustic tokens/mel → waveform, TTFB, chunking | 2 · Dec 3 | 📝 notes written · your words pending |
| 06 | Pipecat: frames, processors, pipelines | 2 · Dec 3 | 📝 notes written · your words pending |
| 07 | Measuring latency honestly: clocks, p50/p95 | 3 · Dec 4 | 📝 notes written · your words pending |
| 08 | VAD and turn detection | 3 · Dec 4 | 📝 notes written · your words pending |
| 09 | Barge-in and cancellation (+ pause-then-decide, Dec 6) | 3 · Dec 4 | 📝 notes written · your words pending |
| 10 | WER/CER, Hinglish normalization, code-switch errors | 4 · Dec 5 | 📝 notes written · your words pending |
| 11 | How Whisper-style models work, and why code-switching is hard | 4 · Dec 5 | 📝 notes written · your words pending |
| 12 | Endpointing: silence vs semantic vs prosody, the latency/cut-off trade-off | 5 · Dec 6 | 📝 notes written · your words pending |
| 13 | macOS Accessibility API + TCC permissions | 6 · Dec 6 (early) | 📝 notes written · your words pending |
| 14 | Screenshots and vision models | 7 · Dec 8 | 📝 notes written · your words pending |
| 20 | [Pointer gestures: cursor tracking, circle/dwell detection, AX hit-testing](20-pointer-gestures.md) (D-028) | 7 · Dec 8 | 📝 |
| 21 | [On-device OCR: reading the pixels the user circled](21-on-device-ocr.md) (C-026, D-032) | 7 · Dec 8 | 📝 |
| 15 | [Tool calling, agent loops, risk gating](15-tool-calling-risk-gating.md) (D-033) | 7 · Dec 8 | 📝 |
| 22 | [Slot filling: the LLM extracts, code does the date math](22-slot-filling-dates.md) (D-036) | 8 · Dec 9 | 📝 |
| 23 | [What a PDF is, and how merging works](23-pdf-merge.md) (D-037) | 8 · Dec 9 | 📝 |
| 24 | [The background agent: agent loop, sandbox, one permission gate](24-background-agent-sandbox.md) (D-038) | Dec 10 | 📝 |
| 25 | [Live search: grounding, freshness, and the one way out](25-live-search-grounding.md) (D-040) | Dec 10 | 📝 |
| 26 | [Parallel jobs: many tasks, one voice](26-parallel-jobs.md) (D-041) | Dec 15 | 📝 |
| 16 | Wake word / keyword spotting (FAR/FRR) | 7 · Dec 8 | ☐ |
| 17 | CDP and Playwright | 8 · Dec 9 | ☐ |
| 18 | Evals: success rate, flakiness | 8 · Dec 9 | ☐ |
| 19 | Echo cancellation (AEC), built: Apple VPIO transport | 1 · Dec 2 (moved up) | 📝 notes written · your words pending |

Stretch only: agent memory design.
