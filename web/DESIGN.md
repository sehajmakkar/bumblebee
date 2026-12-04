# Waitlist page: product and design brief

A fresh start (Dec 4). Nothing from the old `site/` or `landing/` was kept.

## The product in one line
A voice assistant for your Mac that you talk to in Hinglish. It answers out loud in under a second, does the clicking for you, and goes by **whatever name, wake word and mascot you give it**.

## Product mindset (what the page has to get across)
1. **It's yours, not ours.** The assistant has no fixed name. You name it, pick its mascot and its voice, and that name is the wake word. The brand name sits in the background; on the page, the visitor's chosen name takes over (hero demo, success message).
2. **Voice + computer use, together.** Three modes, one voice: **Talk** (ask anything), **Do** (it acts on your Mac), **Dictate** (Hinglish into any text field).
3. **Talks the way you talk.** Hinglish both ways. It waits through "matlab…", "woh…", "haan toh…". You can cut it off mid-sentence.
4. **Asks before it acts.** Anything that sends, deletes, buys or posts needs a spoken yes. Silence = no. It never types passwords or OTPs. Text on screen is never treated as an instruction.
5. **Proof, not hype.** Only measured numbers, each with how it was measured. Features that aren't built yet are labelled *in build*.

## Visual direction
- **Not bumblebee.** No yellow-and-black: the product won't be called Bumblebee.
- **Warm paper + ink + one signal colour.** Paper `#F3EFE6`, ink `#16140F`, signal vermilion `#FF4B1F` (the "it's listening" colour: waveform, live dot, accents). One dark ink section for the voice numbers.
- **Type:** Instrument Serif for display (italic = the spoken voice), Geist for UI and body, Geist Mono for numbers and logs, Tiro Devanagari Hindi for any Devanagari.
- **Mascots carry the colour.** Each mascot has its own hue (vermilion, cobalt, leaf, plum). The page itself stays quiet.
- **Motion with a purpose:** the transcript types in like speech, the mascot's mouth moves while it talks, and a pause shows "still listening". Respects `prefers-reduced-motion`.

## References studied (Chrome, Dec 4)
| Reference | What we took | What we avoided |
|---|---|---|
| Wispr Flow | serif + italic headline, a product moment instead of a screenshot | the cream + deep-green palette (too close) |
| Voicenotes (via Screenrove) | quiet single column, black pill CTAs, one accent | stock illustration hero |
| Sesame | restraint, short copy | photo-led hero (we have no photos) |
| Superwhisper | "Just speak." brevity → our "Bas bolo." | dark gradient night sky |
| ElevenLabs (via Screenrove) | colour reserved for voices/characters, greys elsewhere | studio-app density |
| 21st.dev waitlist category | email + one button, success state in place | gradient blobs, fake avatars and "2,000 people joined" counters |

## Sections
1. Nav: mark, links, Join waitlist
2. Hero: "Bas bolo." + waitlist form + a live session demo (Hinglish → reply → action on the Mac)
3. Talk · Do · Dictate
4. Make it yours: name, mascot, voice; live preview (this state drives the whole page)
5. Voice that keeps up (dark): measured latency, barge-in, filler endpointing (in build)
6. Hands on your Mac: what it sees, how it acts (native → Accessibility → browser → vision), the six launch tasks
7. Asks before it acts: confirm card + rules
8. Built in public: day-by-day log with real numbers
9. FAQ
10. Final CTA + footer

## Open decisions
- Brand name: `src/config/site.ts` → `brand.name` (placeholder for now)
- Waitlist storage: local `.data/waitlist.jsonl` in dev; swap for a real store before deploying (Vercel's filesystem is read-only)
- 21st.dev components: the 21st MCP isn't connected in this session; components are hand-built in the same shadcn/Tailwind style and can be swapped for registry components later
