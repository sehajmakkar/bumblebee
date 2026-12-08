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

## Look: a museum (Dec 8)
The hero's marble sculpture sets the theme for the whole page. **The site is a museum:** the hero is the entrance and each section is a numbered room (Room I–VII). Old marble hangs on the walls, and the new voice features are drawn live over it in the visitor's cursor colour.
- **Wall:** graphite `#0a0b0d` (gallery wall `#161617` behind pieces). No hue in backgrounds.
- **Stone:** Carrara texture (`assets/marble/texture.jpg`) for columns, tablets, steps and slabs, washed with ivory `#ece8e1` so text stays readable. Ink `#1a1917` on stone.
- **Exhibit labels:** every piece carries an ivory plaque (`Plaque`): No., serif title, one line, one measured number. Small pieces get a one-line plaque whose sentence slides up on hover.
- **Type:** Geist for text and the first half of each title; **Instrument Serif italic** for the second half and for plaques (the old museum voice); Geist Mono for labels and numbers. Apple UI stays Geist plus Liquid Glass.
- **Motion (motion/react):** rooms rise in with a blur-up; columns grow from their bases; on hover a gallery light follows the cursor and each piece switches on (the bust's waveform, the pointer's circle, ruko's flatline, the robot's scan, the thinker's "matlab… hold"). Static with reduced motion.
- **Art:** 8 generated marble pieces (Figma image generation, gpt-image, Dec 8, 2026, file "Broski hero concepts") in `src/assets/marble/`: bust-voice, hand-point, hand-stop, robot-look, thinker, scales, hall, texture.

## Liquid Glass (Dec 6)
Mac-native controls come from the Liquid Glass UI kit (liquidglass.onemorethink.dev, MIT), installed with the shadcn CLI into `src/components/liquid-glass/`. **Those files are copied verbatim and never edited**; we style them only through props and classes. `@ui-sdk/core` and `@ui-sdk/react` are pinned to exactly `0.1.0-beta.13`.

| Where | Kit component |
|---|---|
| Cursor colour picker | `GlassTabs` |
| Waitlist Join | `GlassActionButton` with `sweep`: the page leans in while the request runs, then a ring opens from the button and the field turns into the email they joined with. Greys only (`colors`), never the kit's rainbow palette. |
| Risk gate | `GlassSlideToConfirm` "Slide to say haan" (stands in for the spoken yes) |
| FAQ | `GlassAccordion variant="tiles"` |

**Backdrop:** glass bends what's behind it, so the FAQ sits on `Wallpaper` (the hero sits on the painting): graphite, a faint neutral light, the 64 px grid. **No hue in backgrounds** (no purple/blue/cyan auroras, no neon). Colour lives only in the cursor colour.

## Page (`components/site/museum.tsx`)
1. **Entrance (hero):** a full-bleed **generated museum sculpture**: a reclining Roman talks while a marble robot in a toga works a marble 1984-style Mac. The idea without words: the AI uses the computer for you, and the old Mac means macOS. Made with Figma image generation (gpt-image), Dec 6, 2026, file "Broski hero concepts"; `src/assets/hero-marble.jpg`. **Desktop:** hero is `min(100svh, 62vw)` tall; the sculpture is scaled 1.1 from its top-right (`origin-[92%_0%]`) so it grows away from the copy. Copy sits at the left edge: mono eyebrow, headline `clamp(40px, 4.6vw, 88px)`, glass waitlist form. **Phones:** crop at `object-[94%_center]`. The Caravaggio painting is still available as `Hero art="caravaggio"`. Under it: the measured p50, then **the stage** (a desktop where the named cursor does a spoken task) and the name/colour controls. No nav for now.
2. **Room I · The collection:** a bento of six marble pieces, one per feature (Speaker 0.64 s, Pointer 13/14 NEW, Ruko 5 ms, Look 0.62 s, Pause 13% → 6%, Scales), plus an unpolished slab "Actions, next." labelled *in the studio*.
3. **Room II · Pointing:** a light marble room. A real interaction: draw a loop around a Terminal line (or dwell on it) and the trace shows the gesture, the drawn size and time, the `pointed:` text and a Hinglish answer. A loop that hits no line asks about the whole window, like the agent does.
4. **Room III · Architecture:** the pipeline as a temple: pediment "voice-to-voice 0.64 s", six fluted columns (one per stage with its p50 ms), a stylobate whose slabs are as wide as each stage's time, and three wings off the critical path (screen context 82 ms, vision 0.62 s, pointing 30 Hz).
5. **Room IV · Listening:** two marble stelae with inscribed timelines: endpointing (cut-offs 13% → 6%) and barge-in (5 ms).
6. **Room V · Computer use:** a staircase of the four tiers (native → AX → browser → vision), the risk gate with the scales and `GlassSlideToConfirm`, and the four rules. Labelled *in the studio* because the executor isn't built.
7. **Room VI · Catalogue:** On view / In the studio / Next acquisition.
8. **Room VII · Visitor information:** FAQ on glass tiles.
9. **Exit:** the column hall, “{name}, shuru karein?” in serif italic, waitlist form above the robot at the end of the hall.

## Honesty rules
- Only measured numbers: V2V p50 0.64 s / p95 0.84 s (Dec 4, 10 turns, M4, wired earphones); cut-offs 13% → 6% (Dec 6); screen snapshot 82 ms warm, vision 0.62 s warm, pointing 13/14 gestures detected in the first live test (Dec 8, re-test pending); barge-in 5 ms VAD→silence (5/5); 11/11 interruptions stopped the bot; latency split p50: VAD silence 200, STT 185, turn 4, LLM first token 142, first sentence 36, TTS first byte 81 ms.
- Targets are labelled as targets (filler false-cutoff ≤ 5%).
- The computer-use demo is labelled as the behaviour being built, not a recording.
