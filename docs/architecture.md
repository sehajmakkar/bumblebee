# Architecture

Status as of **Dec 4 (Day 3)**. Solid boxes are built; dashed boxes are planned. Measured numbers come from `docs/analysis/`.

## 1. Runtime pipeline (built)

```mermaid
flowchart LR
    subgraph mac["Your Mac (local)"]
        mic(["🎙️ wired headset mic"])
        spk(["🎧 earphones"])
        subgraph vpio["VPIO transport · Apple voice processing"]
            aec["AEC: mic − bot echo<br/>48 kHz → 16 kHz<br/>(100 ms tap blocks, C-004)"]
            play["AVAudioPlayerNode<br/>24 kHz · 60 ms lead<br/>flush on interrupt"]
        end
        vad["Silero VAD<br/>start/stop 0.2 s"]
        turn["Smart Turn v3<br/>end-of-turn model<br/>(3 s fallback)"]
        agg["User aggregator<br/>turn start/stop → context"]
        track["BotSpeechTracker<br/>(echo-guard backstop, off)"]
        asst["Assistant aggregator<br/>only what was actually spoken"]
        obs["UserBotLatencyObserver<br/>→ logs/turns.jsonl"]
    end
    subgraph cloud["Cloud APIs (kept-open connections)"]
        stt["Sarvam STT<br/>saaras:v4 · codemix<br/>WebSocket · ~135 ms"]
        llm["Groq LLM<br/>qwen3.8-27b · reasoning off<br/>HTTPS stream · ~150 ms TTFT"]
        tts["Cartesia TTS<br/>sonic-3.6 · Dev (male)<br/>WebSocket · ~80 ms TTFB"]
    end
    mic --> aec --> stt --> agg
    aec -.->|audio| vad --> agg
    vad -.->|silence| turn --> agg
    agg -->|context| llm --> track -->|sentences| tts --> play --> spk
    play -.->|reference signal| aec
    play --> asst -->|history| agg
    obs -.-|timestamps every stage| agg
```

**Swap points (config only):** STT `sarvam | deepgram` · LLM `groq | cerebras | google` · TTS `cartesia | sarvam` · transport `vpio | pyaudio` (falls back to PyAudio + echo guard if VPIO can't start).

## 2. One turn, including barge-in (built)

```mermaid
sequenceDiagram
    autonumber
    participant U as You
    participant A as VPIO (AEC)
    participant V as VAD + Smart Turn
    participant S as Sarvam STT
    participant L as Groq LLM
    participant T as Cartesia TTS
    participant P as Speaker

    U->>A: "yaar PDF merge karoge?"
    A->>S: 16 kHz audio (streaming)
    A->>V: same audio
    Note over V: 200 ms silence → VAD stop<br/>Smart Turn: COMPLETE? (else wait ≤ 3 s)
    V->>S: flush → final transcript (~135 ms)
    S->>L: user turn + history
    L-->>T: first sentence (~150 ms TTFT)
    T-->>P: first audio byte (~80 ms)<br/>+ ~140 ms leading silence (hidden today)
    P-->>U: reply plays
    Note over U,P: p50 ≈ 0.66 s logged · ≈ 0.85 s as heard (no stalls, Dec 4 00:36)
    U->>A: "ruko ruko" (barge-in)
    A->>V: speech start (echo already removed)
    V->>L: InterruptionFrame → cancel stream
    V->>T: cancel TTS context
    V->>P: player.stop() → silence now
```

## 3. Where the time goes (Dec 4 00:36 Cartesia run, p50, ms)

```mermaid
pie showData
    title One turn without stalls (p50 ≈ 658 ms logged + ~140 ms silence)
    "VAD silence wait" : 200
    "STT final (Sarvam)" : 185
    "Turn detection" : 4
    "LLM TTFT (Groq)" : 142
    "First sentence" : 36
    "TTS first byte (Cartesia)" : 81
    "TTS leading silence (hidden)" : 140
```

## 4. Target architecture (P3–Ship)

```mermaid
flowchart TB
    trig["Trigger<br/>hotkey (Day 3) · 'Bumblebee' wake word (Day 7)"]:::plan
    voice["Voice loop<br/>(section 1, built)"]
    ep["Hinglish endpointing<br/>fillers · '?/।' finals · backchannel filter (Day 5)"]:::plan
    ctx["Context snapshot (Day 6)<br/>app · window · selection · AX tree · screenshot"]:::plan
    brain["LLM router<br/>fast: Groq qwen · vision/plan: Gemini"]:::plan
    exec["Agent executor (Days 7–8)<br/>risk gate → verbal confirm · kill switch · action log"]:::plan
    t1["T1 native / AppleScript"]:::plan
    t2["T2 Accessibility API"]:::plan
    t3["T3 browser CDP"]:::plan
    t4["T4 vision (stretch)"]:::plan
    evals["Evals + benchmark<br/>STT bench (Day 4) · 6 tasks × 10 runs (Day 8)"]:::plan
    swift["Swift menu-bar pill UI<br/>(post-ship)"]:::post

    trig --> voice
    ep --> voice
    voice <--> brain
    ctx --> brain
    brain --> exec --> t1 & t2 & t3 & t4
    exec -.->|confirm out loud| voice
    evals -.-|measures| voice & exec
    swift -.-|local websocket| voice

    classDef plan stroke-dasharray: 5 5
    classDef post stroke-dasharray: 2 6,opacity:0.6
```

## 5. Phase status

| Phase | Plan | Status (Dec 4) |
|---|---|---|
| P1 Voice loop (Days 1–3) | p50 V2V ≤ 1.2 s over ≥ 20 turns, barge-in 10/10, every turn logged | ✅ p50 0.78–1.06 s over 47 turns · ✅ logged + per-session report · 🟡 barge-in works but its latency isn't measured yet · ❌ hotkey |
| Unplanned, done | | ✅ AEC via Apple VPIO · ✅ provider swap + shootout (Day 2 work) |
| P2 Voice depth (Days 4–5) | STT benchmark, endpointing, barge-in ≤ 200 ms, V2V < 1.0 s | 🟡 Smart Turn stalls in 10–30% of turns, persona v2 and leading-silence trim queued |
| P3 Context (Day 6) | snapshot off critical path | ⬜ |
| P4 Actions + wake word (Days 7–8) | 6 tasks ≥ 8/10, verbal confirm | ⬜ |
| Ship (Day 9) | write-up, README, demo | ⬜ |
