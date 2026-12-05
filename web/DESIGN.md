# Broski waitlist page: brief (v4)

v1 (cream SaaS template), v2 (ASCII film) and v3 (crayon stickers) are dropped. v3 read as childish. v4 is precise and technical: it shows the product working (an agent cursor doing a spoken task on a Mac) and the engineering under it (the real pipeline, with measured numbers).

## Product
**Broski** is a voice agent for your Mac. You talk to it in Hinglish, it answers in under a second and does the clicking. You give it a name (the name is its wake word) and a cursor colour, so it is yours. It asks out loud before it sends, deletes, buys or posts. "Ruko" stops it.

## References studied (Dec 6, 2026)
YC companies found through the YC directory (searches: "computer use agent", "voice computer", "dictation"), plus Screenrove captures.

| Reference | What we take |
|---|---|
| **Cua** (cua.ai, YC) | Near-black page with **light macOS desktop mocks** inside it. Agent cursors are coloured arrows separate from the user's. An "Agent access" panel whose permissions tick to Allowed. |
| **Aqua Voice** (aquavoice.com, YC W24) | A Mac window with a **voice pill under it and the live transcript below the pill**, fillers dimmed. A before/after dictation card with the fillers marked. |
| **Orgo** (orgo.ai, YC) | Centered black hero, a quiet badge, a live desktop right under the fold. |
| **Bytebot** (bytebot.ai, YC) | The cursor clicking a real control with a click ripple. |
| **Char** (char.com, YC S25) | Mac-native restraint: one window, one headline, nothing else. |
| Neon, Checkly (Screenrove, captured Oct 2026) | Mono eyebrows, hairline-grid sections, diagrams and numbers as the product visual. |
| Glide BYOA (Screenrove) | Agent transcripts in mono with tool calls as small chips. |

We take structure and ideas only. No copy, logos or assets from any of them.

## Look
- **Ground:** graphite `#0a0b0d`, hairline borders `white/8%`, a faint 64 px grid in places.
- **Desktop stage:** light, warm macOS desktop (like Cua's) so it pops off the dark page. Generic apps only (Chat, Terminal, Notes), no real logos.
- **Accent:** one signal colour, lime `#c6f36d` by default. The visitor's cursor colour replaces it in the demo.
- **Type:** Geist for text and headlines (tight tracking), Geist Mono for labels, traces and numbers.
- **Motion:** the cursor glides on a calm ease, clicks ripple, the trace ticks in. Everything pauses offscreen and is static with reduced motion.

## Liquid Glass (Dec 6)
Mac-native controls come from the Liquid Glass UI kit (liquidglass.onemorethink.dev, MIT), installed with the shadcn CLI into `src/components/liquid-glass/`. **Those files are copied verbatim and never edited**; we style them only through props and classes. `@ui-sdk/core` and `@ui-sdk/react` are pinned to exactly `0.1.0-beta.13`.

| Where | Kit component |
|---|---|
| Nav CTA, Apps CTAs | `GlassButton asChild` (tinted white / tinted graphite) |
| Cursor colour picker | `GlassTabs` |
| Waitlist Join | `GlassActionButton` with `sweep`: the page leans in while the request runs, then a ring opens from the button and "On the list as …" lands behind it. Greys only (`colors`), never the kit's rainbow palette. |
| Risk gate | `GlassSlideToConfirm` "Slide to say haan" (stands in for the spoken yes) |
| FAQ | `GlassAccordion variant="tiles"` |

**Backdrop:** glass bends what's behind it, so the FAQ sits on `Wallpaper` (the hero sits on the painting): graphite, a faint neutral light, the 64 px grid. **No hue in backgrounds** (no purple/blue/cyan auroras, no neon). Colour lives only in the cursor colour.

## Page
1. **Nav:** wordmark, links, "Join the waitlist".
2. **Hero:** a full-bleed **generated oil painting** (Caravaggio-style): an automaton works a 1984-style Mac by candlelight while a man lounges with grapes, dictating. The idea, said without words: the AI uses the computer for you, and the old Mac means macOS. Eyebrow, headline and the glass waitlist form sit top-left in the dark band above the figures (32 px under the nav on desktop); on phones the painting starts under the form so nothing covers the automaton's face. Made with Figma's image generation (gpt-image), Dec 6, 2026, file "Broski hero concepts"; `src/assets/hero-caravaggio.jpg`. Known issue: the automaton reads as a woman serving a lounging man; a regenerate with a clearly mechanical automaton is an option. **Variant `/marble`:** same page with the museum-sculpture image (a reclining Roman talks, a marble robot in a toga works a marble 1984-style Mac; `src/assets/hero-marble.jpg`, same Figma file). Monochrome, sits on graphite. Phone crop is pushed right (`object-[94%_center]`) so the talking hand, the robot and the Mac stay in frame. `Hero art="caravaggio" | "marble"` picks the painting. Under the painting: one line of copy and the measured p50, then **the stage**: a desktop where the named cursor does a spoken task (message Rahul with a spoken confirm; "yeh error kya hai?" in Terminal, interrupted by "ruko"). Under it, the voice pill with the live Hinglish transcript and a latency trace. A small control row: name it, pick its colour.
3. **Works in your apps** (based on pinstack's integration-02 section, re-themed dark): two floating mosaics of app tiles around centred copy. There are no integrations, so each tile's tag says how Broski reaches that app: AppleScript, Accessibility or Chrome CDP. Stats are design facts (0 integrations, 3 ways in before vision, 1 spoken yes), not usage numbers. Apps live in one list (`APPS` in `components/site/apps.tsx`) so more can be added. Brand logos are there only to name apps it can drive, never to suggest a partnership.
4. **Pipeline:** the real architecture as a diagram, then the p50 latency split as one stacked bar.
5. **Listening:** filler-aware endpointing ("matlab…" is not the end) and barge-in (stops in 5 ms).
6. **Hands:** the four computer-use tiers, cheapest first, and the confirm gate as an "agent access" panel.
7. **Status:** what works today vs what is being built, by date.
8. **FAQ, waitlist, footer.**

## Honesty rules
- Only measured numbers: V2V p50 0.64 s / p95 0.84 s (Dec 4, 10 turns, M4, wired earphones); barge-in 5 ms VAD→silence (5/5); 11/11 interruptions stopped the bot; latency split p50: VAD silence 200, STT 185, turn 4, LLM first token 142, first sentence 36, TTS first byte 81 ms.
- Targets are labelled as targets (filler false-cutoff ≤ 5%).
- The computer-use demo is labelled as the behaviour being built, not a recording.
