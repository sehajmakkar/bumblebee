# Dec 4 03:52 · Guard live check: no silent turns, but the daily cap hit after 4 turns and replies went Roman

**2026-12-04 03:52** · 6 turns (4 answered, 2 fallback) · STT sarvam saaras:v4 · LLM groq qwen/qwen3.8-27b · TTS cartesia sonic-3.6/dev · vpio · persona v3 · EmptyReplyGuard

## Per turn (ms)
| Time | You said (Sarvam STT) | Bot said | Total | STT | LLM | TTS | Lead. silence* |
|---|---|---|---|---|---|---|---|
| 03:52:24 | क्या हाल है भाई? | Sahi hain bhai, tum sunao? | 663 | 170 | 193 | 95 | 156 |
| 03:52:28 | बढ़िया, आप कौन वैसे? | Main Bumblebee hoon, aapke Mac par chalne wala voice assistant. | 661 | 196 | 189 | 73 | 114 |
| 03:52:34 | क्या-क्या कर लेते हो आप? | Abhi main sirf baat kar sakta hoon, screen control aur actions dono hi coming soon hain. | 638 | 124 | 165 | 73 | 104 |
| 03:52:43 | ये PDF नहीं merge कर सकते क्या मेरी? | Abhi main PDF merge nahi kar sakta, but ye feature jaldi aa raha hai. | 657 | 122 | 252 | 80 | 115 |
| 03:52:52 | और मैं जैसे ये event loop पढ़ रहा था JavaScript में, ये क्या होता है ये सब? | **fallback**: हम्म, इसका जवाब नहीं बन पाया। कुछ और पूछो? (Groq 429, daily cap) | 745† | 133 | — | 71 | 103 |
| 03:53:03 | Event Loop क्या होता है JavaScript में? | **fallback** (Groq 429, daily cap) | 498† | 111 | — | 139 | 89 |

\*TTFA − TTFB from Pipecat's log. †Not a real answer: no LLM stage. These two rows are in `turns.jsonl` and would skew any stats over this run.

**4 answered turns: p50 659 ms** (range 638–663), ≈ 0.82 s as heard (+ ~115 ms leading silence + ~50 ms tap).

## Findings
1. **The guard works live (C-011/D-016).** Both turns where Groq returned an error spoke the fallback within 0.5–0.75 s instead of going silent. The fallback was saved to history (`assistant: हम्म, इसका जवाब नहीं बन पाया…`), so there was no user-user pile-up.
2. **The Groq daily cap (C-012) hit again after only 4 turns:** `TPD Limit 200000, Used 199656`. The rolling window refills slowly (a few hundred tokens per minute), so live testing on the free tier is effectively over for today. D-017 moved evals off Groq, but live runs still need Groq Dev tier, or Cerebras live at 5 requests/min and ~590 ms TTFT.
3. **Regression: all 4 replies were Roman Hinglish** ("Sahi hain bhai", "Main Bumblebee hoon"), against D-008 (Devanagari for Hindi words, English letters for English words). At 03:04, persona v2 gave mixed script on 10/10 turns. Not yet clear whether persona v3 causes it or it's sampling (the first reply sets a pattern the rest copy). **`persona_check` has no rule for this**, which is why it scored v3 34/36: a gap in the eval, not a pass.
4. D-015 ended the long event-loop turn by transcript again (Smart Turn said INCOMPLETE; 257 ms grace).
5. Stale metric: after the 429, Pipecat logged `GroqLLMService TTFB: 8.414s` when the next turn started (the failed request's TTFB timer stopped late). It's not a real latency; ignore it.

## Next
- Add a `roman_hindi` rule to `persona_check` (Hindi in → no Devanagari out = fail) and compare v2 vs v3 on Cerebras to find the cause.
- Skip fallback turns in `latency_report` (no LLM stage → not a V2V sample).
- Decide on the live LLM budget: Groq Dev tier vs Cerebras live.
