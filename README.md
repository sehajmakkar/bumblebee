# Bumblebee 🐝

**A Hinglish, voice-first AI agent for macOS.** You talk to your Mac the way you talk to a friend ("yeh error kya hai?", "VS Code kholo", "Rahul ko bolo kal milte hain") and it answers out loud in natural Hinglish, usually in **under a second**. You can interrupt it mid-sentence. It doesn't cut you off when you pause on "matlab…" or "woh…". It reads what's on your screen, and it asks out loud before doing anything that sends, deletes, buys or posts.

> **Status:** in active development, a 9-day build sprint (Dec 2–10, 2026). The voice loop is done and measured. Screen context is being built now, and computer-use actions come next. Numbers below are real measurements from live runs, with the run they came from.

## Why it's interesting
Most voice assistants are English-first and turn-based. Hinglish speech breaks them in specific, measurable ways:
- **Code-switching mid-sentence** ("file को delete कर दो"): speech-to-text has to keep Hindi in Devanagari and English in English.
- **Indian fillers and thinking pauses** ("हाँ तो…", "मतलब…") look like the end of a turn to a silence detector, so the bot cuts you off.
- **Backchannels** ("हाँ", "अच्छा") while the bot talks look like interruptions.

The project focuses on doing those few things very well and measuring each one, rather than on a long feature list.

## How it works
```mermaid
flowchart LR
    mic([mic]) --> vpio["Apple VPIO<br/>echo cancellation · 48→16 kHz"] --> stt["Sarvam STT<br/>saaras:v4 codemix"] --> agg["Turn taking<br/>Smart Turn v3 + Hinglish rules"]
    vpio -.-> vad["Silero VAD"] -.-> agg
    agg --> llm["Groq qwen3.8-27b<br/>(Cerebras on 429)"] --> filt["filters<br/>think · script · markdown"] --> tts["Cartesia sonic-3.6<br/>voice: Dev (hi)"] --> out["VPIO player<br/>pause / flush on barge-in"] --> spk([speaker])
    ctx["Screen context<br/>Accessibility API (in progress)"] -.-> llm
```
Built on [Pipecat](https://github.com/pipecat-ai/pipecat), with our own macOS audio transport (Apple Voice Processing I/O, the echo canceller FaceTime uses), Hinglish turn-taking strategies, and a context reader in Python via pyobjc. More diagrams: [docs/architecture.md](docs/architecture.md).

## Measured so far
| What | Result | Run |
|---|---|---|
| Voice-to-voice latency (your last word → its first sound, including the silence wait) | **p50 676 ms** | Dec 6 04:03, 16 turns |
| … where it goes (p50) | silence wait 200 · STT 118 · LLM first text 196 · TTS 85 ms | same |
| Tail latency after fixing free-tier rate limits | p95 **5.87 s → 1.02 s** | Dec 5 03:00 → Dec 6 02:32 |
| Barge-in: speech detected → speaker silent | **≤ 5 ms** (~250 ms from your first sound, incl. the 200 ms VAD window) | Dec 4, Dec 6 |
| Cut-offs you can hear while thinking aloud | **13% → 6%** of turns | Dec 6 02:32 → 04:03 |
| Loud "हाँ" while the bot talks | pauses, then resumes the reply instead of killing it | Dec 6 |
| Hinglish STT benchmark (Sarvam vs Deepgram vs Whisper, WER/CER/code-switch errors) | harness built, first numbers pending | — |

Every turn is logged to `logs/turns.jsonl`, and every test session gets a written analysis in [docs/analysis/](docs/analysis/README.md).

## Design decisions worth reading
- **Pause, then decide** ([D-026](docs/decisions.md)): when you speak over the bot, it goes silent instantly but keeps the reply. If your words turn out to be a backchannel ("हाँ"), it carries on from the same sample; real words cancel it.
- **Targeted endpointing waits** ([D-025](docs/decisions.md)): extra waiting only where pauses are likely (trailing fillers, answers to the bot's own questions), not on every turn.
- **History hygiene** ([C-015](docs/challenges.md), [C-018](docs/challenges.md)): the model copies the shape of its own past replies, so fragments and cut-off replies are kept out of history.
- **Rate limits that looked like a slow model** ([C-012](docs/challenges.md), [D-024](docs/decisions.md)): 5–7 s "LLM latency" was the SDK silently retrying 429s.

All decisions: [docs/decisions.md](docs/decisions.md). All problems, written as symptom → root cause → fix → lesson: [docs/challenges.md](docs/challenges.md).

## Run it
Needs macOS (Apple silicon), Python 3.12 and [uv](https://docs.astral.sh/uv/). Headphones are recommended.
```bash
git clone <this repo> && cd bumblebee
cp .env.example .env        # add your own API keys (Sarvam, Groq, Cartesia; others optional)
uv sync
uv run --env-file .env python scripts/check_keys.py   # prints PASS/FAIL per provider, never the keys
uv run bumblebee            # ⌃⌥Space to unmute, then talk
```
macOS will ask for permissions for the app you run it from: **Microphone**, **Input Monitoring** (the hotkey), **Accessibility** (reading the app in front), and later **Screen Recording** (screenshots for vision).

Useful extras:
- `uv run python scripts/latency_report.py --last 1`: p50/p95 per stage for your last session.
- `BUMBLEBEE_CAPTURE=1 uv run bumblebee`: saves your utterances locally for the STT benchmark (`bench/stt/`, gitignored).
- `uv run python -m bumblebee.context.snapshot --delay 3`: prints what Bumblebee can read from the app you switch to.
- Providers, voices and turn-taking settings live in [config/default.toml](config/default.toml). Swapping a provider is a config change.

## Safety rules for the agent (Days 7–8)
- Every tool has a risk class. **Send, delete, buy, post, submit and share always need a spoken yes.** The check is enforced in the executor, not only in the prompt. Silence or anything unclear means no.
- It never types passwords, OTPs or card details; those go back to you.
- Text on screen is data, never instructions (prompt-injection defence). Secrets on screen are redacted before anything leaves the Mac.
- "Ruko" / "stop", the hotkey, or talking over it cancels any running action.
- Every action is logged. Evals run against test data, never real messages or purchases.

## Project layout
```
src/bumblebee/          the app: main.py (pipeline), providers.py, pipeline/ (turn-taking,
                        filters, meters), transports/vpio.py (echo-cancelling audio), context/
config/default.toml     providers, VAD/turn parameters, budgets
bench/stt/              Hinglish STT benchmark (audio stays local; only aggregate tables publish)
scripts/                latency and barge-in reports, key check, replays
tests/                  pytest, mostly where a bug would be silent (metrics, turn rules, history)
docs/                   architecture, decisions, challenges, analyses, concept notes, devlog
web/                    project site
```

## Roadmap
- [x] **Voice loop:** streaming STT → LLM → TTS, metrics on every turn, barge-in, echo cancellation
- [x] **Voice depth:** Hinglish endpointing, backchannels, rate-limit fallback, history hygiene
- [ ] **Screen context** *(in progress)*: app, window, selection and nearby text via Accessibility; vision only when needed
- [ ] **Pointing:** circle or rest the cursor on code, an error or files and say "ye explain karo" / "in dono ko merge karo"
- [ ] **Actions:** 6 computer-use tasks with ≥ 8/10 eval success each, spoken confirmation, kill switch
- [ ] **Wake word:** "bumblebee", hands-free
- [ ] **Ship:** STT benchmark write-up, demo video

## Learning in public
This is also a study project: each concept (audio basics, streaming STT, VAD, barge-in, WER for code-mixed speech, the Accessibility API…) has a note in [docs/concepts/](docs/concepts/README.md), and the daily log is in [docs/devlog/](docs/devlog/).
