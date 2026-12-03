# day-02-a · midday · hook: LLM TTFT shootout

## Main (247 chars)
```
Building Bumblebee — Day 2
Raced 6 LLMs on Hinglish voice replies, measuring time to the first word it would actually say, not the first token.
Winner: qwen3.8 on Groq at 220 ms. Gemini's free tier took 4 s that day.
For voice, TTFT is everything.
```

## Alternative (222 chars)
```
Building Bumblebee — Day 2
For a voice agent the only LLM metric that matters is time to the first spoken word.
Groq qwen3.8: 220 ms. Same model on Cerebras with thinking on: never said a word, spent every token reasoning.
```

**Attach:** Screenshot of the `latency_compare.py llm` table (model, p50 TTFT, sample Hinglish reply).
