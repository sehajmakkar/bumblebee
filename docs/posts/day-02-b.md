# day-02-b · evening · hook: p50 4.7 s → 0.78 s

## Main (249 chars)
```
Building Bumblebee — Day 2
Morning: my Hinglish voice agent took 4.7 s to reply (p50).
Evening: 0.78 s.
No clever tricks. Measured every stage, then swapped providers: Sarvam STT, Groq qwen, plus Apple's echo cancellation so it stops hearing itself.
```

## Alternative (219 chars)
```
Building Bumblebee — Day 2
Same Mac, same mic, same Hinglish questions. Reply time went from 4.7 s to 0.78 s in one day.
Per-stage timing showed the LLM queue and turn detection eating seconds. Measure first, then swap.
```

**Attach:** Side-by-side screenshot of two latency breakdowns (old stack 4.7 s vs new 0.78 s), or a 20 s clip of a quick Hinglish exchange.
