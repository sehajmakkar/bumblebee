# 04 · LLM streaming: TTFT, tokens/sec, reasoning models
*Taught: Day 1–2 · Code: `src/bumblebee/providers.py` (`make_llm`), `scripts/latency_compare.py llm`*

## In my words
> TODO (you): 2–4 lines, as if explaining it to an interviewer. (`/wrap` will ask you.)

## Explanation
LLMs write one token at a time. Streaming lets TTS start on the first sentence while the rest is still being written. For voice, **TTFT (time to first token)** matters, not throughput: any modern LLM writes faster than TTS speaks.

## Under the hood
- TTFT = network + queue + **prefill** (reading the whole prompt and history) + the first decode step.
- What makes it worse: long history, a shared free-tier queue, **reasoning/thinking tokens** produced before any visible text.
- Measure **time to the first *spoken* token** (content only); reasoning tokens don't count.

## Numbers to remember (warm, from my Mac)
| Model | First spoken token p50 |
|---|---|
| **Groq qwen3.8-27b, reasoning off** | **220 ms** |
| Cerebras gpt-oss-120b, reasoning low | 371 ms |
| Groq gpt-oss-120b | 788 ms |
| Gemini 3.5 flash-lite (free tier) | 772 ms (Day 1) → **4,045 ms** (Day 2) |
Live in the pipeline: Groq qwen ~135–195 ms p50; the first call of a session is ~0.3–0.7 s (cold connection).

## In Bumblebee
`[llm] provider = "groq"`, `reasoning_effort = "none"` passed via Pipecat `Settings.extra`. Cerebras and Gemini are one config line away.

## Interview questions
**Q:** Why does TTFT dominate voice latency more than tokens/sec? **A:** TTS consumes text slower than any modern LLM produces it, so only the start matters.
**Q:** Why disable reasoning for a voice bot? **A:** Thinking tokens delay the first spoken word. Without `none`, Cerebras qwen spent all 300 tokens thinking and never spoke.

## Gotchas
- "Reasoning off" isn't a guarantee: qwen still leaked `</think>` into speech (C-009). Filter the stream before TTS.
- Free tiers have unpredictable latency (Gemini 0.77 s → 4 s in a day) and rate limits (Cerebras RPM).
