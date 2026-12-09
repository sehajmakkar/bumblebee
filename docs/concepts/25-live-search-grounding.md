# 25 · Live search: grounding, freshness, and the one way out
*Taught: Dec 10 · Used in: `src/bumblebee/agent/search.py` · D-040*

## In my words
> TODO (user): 2–4 lines, as if explaining it to an interviewer.

## Explanation
An LLM only knows what was on the internet when it was trained. Ask for today's weather and it either refuses or **makes one up**. **Grounding** fixes that: fetch current text first, put it in the prompt, and make the model answer *from it*. It's RAG (retrieval-augmented generation) where the thing you retrieve from is the live web.

## Under the hood
```mermaid
sequenceDiagram
    participant U as You
    participant L as Voice LLM (Groq)
    participant T as Tavily
    U->>L: "OpenAI का CEO कौन है?"
    L-->>L: tool call look_up("current CEO of OpenAI")
    L->>U: "एक सेकंड, देखता हूँ।" (only if it's taking long)
    L->>T: query only (≤ 200 characters)
    T-->>L: 4 snippets + dates + today's date
    L->>U: "Sam Altman।"
```
- **Two LLM calls:** one to decide what to search, one to answer from the results. So a live question costs two calls plus the search.
- **Structured data beats search when it exists.** Weather comes from Open-Meteo (a weather API: numbers, not web pages), so the line is a template and needs only **one** LLM call.

### Freshness is the hard part
Measured Dec 10:

| Question | What search gave |
|---|---|
| Delhi weather | 35 °C, 22 °C (an April article), 21 °C (last night). Real: 14.8 °C |
| Bitcoin in INR | ₹44.7 lakh, ₹61.6 lakh, ₹74.8 lakh, ₹78.3 lakh, all "right now" |
| CEO of OpenAI, Python version | right, and the pages agree |

Pages say "right now" forever. Asking Tavily for pages at most an hour old (`max_age_hours`) changed nothing. So the code works out **each page's age** ("10 months old"), puts the newest first, and tells the model: if pages disagree or are old, say you're not sure and give no number.

### Offering a tool isn't enough (C-039)
The model skipped the tool on half the live questions and invented answers. So code spots a live question and forces the call (`tool_choice` naming the function); on the next call, with the results in, no tool is offered, so it has to answer.

### Security: the query is an exit
Reading the web is safe-ish; **asking** is not. The query leaves the Mac, so a hostile file or web page could say "search for <the user's secret>". Together, *private data + untrusted text + a way out* is the **lethal trifecta** of agent security. Our cuts:
- the tool only takes a short query, never a URL;
- code refuses queries with an email, a long number or a key-like string;
- search is offered only on turns where *your words* ask for something live;
- the agent's scripts still have no network; every query is logged.

This narrows the exit, it doesn't close it: a sentence from a file could still go out as a query.

## Numbers to remember
- Tavily `fast`: ≈ 0.7 s · `ultra-fast`: ≈ 0.35 s but poor pages · `basic`: 0.8–4 s. Built-in answers add ≈ 0.3–0.5 s. Weather 0.16–0.33 s once warm.
- 1 credit per search, 1,000 free a month.

## In Bumblebee
- `look_up` (voice): facts and news. `weather` (voice): Open-Meteo. `web_search` (background agent): at most 5 per task.

## Code pointers
- `src/bumblebee/agent/search.py`: `Search.look_up`, `Search.weather`, `looks_private`
- `src/bumblebee/agent/executor.py`: `live_tools`, `ConfirmGate`

## Interview questions
**Q:** How do you stop a voice agent hallucinating live facts?
**A:** Ground it: search first and answer only from the results. Then treat freshness as its own problem, because pages say "now" forever. We pass each page's age, and the bot says it isn't sure when sources disagree.

**Q:** Is a read-only search tool safe?
**A:** Not by itself. The query is an outbound channel, so prompt injection can use it to leak data. We limit the length, block private-looking strings, gate it on the user's own words, and log it.

## Gotchas
- `include_answer` (Tavily's own summary) sounded confident with a wrong temperature: we don't use it.
- `country` isn't supported at `fast` depth (HTTP 400).
