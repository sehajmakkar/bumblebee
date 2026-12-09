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
The hero's marble sculpture sets the theme for the whole page. **The site is a museum:** the hero is the entrance and each section is a numbered room (Room I–VI). Old marble hangs on the walls, and the new voice features are drawn live over it in the visitor's cursor colour.
- **Wall:** black marble (Nero Marquina, `assets/marble/texture-dark.jpg`, the white texture inverted with ffmpeg) under a 45% graphite wash, `background-attachment: fixed`, so every dark room is one continuous wall. Panels on it are dark glass (`GLASS`). No hue in backgrounds.
- **Stone:** Carrara texture (`assets/marble/texture.jpg`) for columns, tablets, steps and slabs, washed with ivory `#ece8e1` so text stays readable. Ink `#1a1917` on stone.
- **Exhibit labels:** every piece carries an ivory plaque (`Plaque`): No., serif title, one line, one measured number. Small pieces get a one-line plaque whose sentence slides up on hover.
- **Type:** Geist only, like the hero: every title is two-tone, first half bright, second half dimmed (`white/50` on dark, `ink/40` on stone). Geist Mono for labels and numbers. (Instrument Serif and Space Mono were tried on Dec 8 and dropped: they fought the hero.)
- **Phones (below 768 px): simple motion only (Dec 10).** Nothing moves the whole screen: Join shows its result on the button (the kit's `sweep` page turn is desktop only), the stage's island keeps one size instead of springing, replays play once and rest on their last frame, and the marble wall scrolls with the page instead of `fixed`. `use-wide.ts` is the switch.
- **Motion (motion/react):** rooms come in with one short fade (12 px, no blur); on hover a gallery light follows the cursor and each piece switches on (the bust's waveform, the pointer's circle, ruko's flatline, the robot's scan, the thinker's "matlab… hold"). Static with reduced motion.
- **Art:** 8 generated marble pieces (plus the derived black texture) (Figma image generation, gpt-image, Dec 8, 2026, file "Broski hero concepts") in `src/assets/marble/`: bust-voice, hand-point, hand-stop, robot-look, thinker, scales, hall, texture.

## Liquid Glass (Dec 6)
Mac-native controls come from the Liquid Glass UI kit (liquidglass.onemorethink.dev, MIT), installed with the shadcn CLI into `src/components/liquid-glass/`. **Those files are copied verbatim and never edited**; we style them only through props and classes. `@ui-sdk/core` and `@ui-sdk/react` are pinned to exactly `0.1.0-beta.13`.

| Where | Kit component |
|---|---|
| Waitlist Join | `GlassActionButton` with `sweep`: the page leans in while the request runs, then a ring opens from the button and the field turns into the email they joined with. Greys only (`colors`), never the kit's rainbow palette. |

**Pinned to the light look:** the kit styles its controls with `dark:`, which in Tailwind v4 follows the OS. On a dark-mode Mac the Join button turned translucent with white text. `globals.css` redefines the variant (`@custom-variant dark (&:where(.dark, .dark *))`) and we never set `.dark`, so the kit always renders its light look (white button, black text) and the page looks the same on every Mac.

**Backdrop:** glass bends what's behind it, so glass needs something behind it (`Wallpaper`, or the hero's painting): graphite, a faint neutral light, the 64 px grid. **No hue in backgrounds** (no purple/blue/cyan auroras, no neon). Colour lives only in the cursor colour.

## Page (`components/site/museum.tsx`)
1. **Entrance (hero):** a full-bleed **generated museum sculpture**: a reclining Roman talks while a marble robot in a toga works a marble 1984-style Mac. The idea without words: the AI uses the computer for you, and the old Mac means macOS. Made with Figma image generation (gpt-image), Dec 6, 2026, file "Broski hero concepts"; `src/assets/hero-marble.jpg`. **Desktop:** hero is `min(100svh, 62vw)` tall; the sculpture is scaled 1.1 from its top-right (`origin-[92%_0%]`) so it grows away from the copy. Copy sits at the left edge: mono eyebrow, headline `clamp(40px, 4.6vw, 88px)`, glass waitlist form. **Phones:** crop at `object-[94%_center]`. The Caravaggio painting is still available as `Hero art="caravaggio"`. Under it: the measured p50, then **the stage** (a desktop where the named cursor does a spoken task). The name/colour controls were removed on Dec 8. The stage is drawn as a **real macOS desktop**, not an invented UI: a menu bar (Apple logo, bold app name, that app's menus, status items, "Sat 7 Dec 9:41"), windows with real traffic lights and a 28 px titlebar (`components/site/mac.tsx`), a Messages-style chat, a Terminal window, and a Dock with the **real app icons**, converted from the app bundles' `.icns` on this Mac with `sips` into `public/mac/` (Finder, Safari, Messages, Mail, Calendar, Notes, Terminal, System Settings, Trash). Apple's icons and logo are Apple trademarks: fine for a product mockup, but keep them out of ads and the logo. The stage's **island** (a dark glass pill floating above the dock) carries everything: the state (listening, thinking, speaking, working in Chat, listening for a yes, stopped), the live transcript of both sides, and the latest trace line (`+204 ms end of turn`, `ax click Chat ▸ Rahul`, `gate`). It sits in real pixels over the scaled desktop so it stays readable; on phones it sits under the desktop. No nav for now.
2. **Room I · The collection:** a bento of seven marble pieces, one per feature (Speaker 0.64 s, Pointer 13/14 NEW, Ruko 5 ms, Look 0.62 s, Pause 13% → 6%, Scales), plus a white slab, "The Hands", that links to Room V.
3. **Room II · Pointing:** a light marble room. A real interaction: draw a loop around a Terminal line (or dwell on it). The answer comes from the most telling line circled (the Error line beats the stack, the stack beats the Node version). A loop that hits no line asks about the whole window, like the agent does.
   **Code blocks are real, never styled to look like code.** The Terminal shows Node v20's actual output for `node server.js` on a busy port (captured locally, `NODE_EADDRINUSE` in `mac.tsx`), in SF Mono at Terminal's line height, and circled lines take Terminal's selection blue. The second window runs `tail -n 1 logs/gestures.jsonl` and prints the gesture as the agent logs it (same keys, order and `json.dumps` spacing as `context/injector.py`). The card under it shows the `<screen>` block the LLM gets, in the format of `Pointed.line()`, then the spoken reply.
4. **Room III · Architecture:** one turn, frame by frame. A waterfall of the six p50 stages (bars filled with stone), your last word on the left and the agent's first audio on the right, a playhead and a ms clock that replay the turn 4× slower than real. Three side cards off the critical path (screen context 82 ms, vision 0.62 s, pointing 30 Hz).
5. **Room IV · Listening:** two live replays on dark glass. *Endpointing:* the caption types in, the waveform lights up, a plain silence timer "cuts you off" at the first pause while the agent shows "hold" on both pauses and "end of turn · 204 ms" (VAD 200 + Smart Turn 4) at the end; cut-offs 13% → 6%. *Barge-in:* the agent's waveform plays in the cursor colour, your "ruko" comes in, and its audio goes flat at the flush line, 5 ms after VAD; 11/11.
6. **Room V · Actions (`actions.tsx`, Dec 10):** what it does today. Left, on white stone, the background agent: a real Finder list window (macOS's own file icons) with the compressed PDF it made. Right, on glass, the quick jobs, each with the time its action took. Under them: it asks first, it's sandboxed, "ruko" stops it. The computer-use staircase and the Catalogue room were removed on Dec 8.
7. **Room VI · Visitor information (`faq.tsx`):** six short questions in a plain list with hairlines. No glass; the answer opens in 200 ms.
8. **Exit:** the column hall, “{name}, shuru karein?” in serif italic, waitlist form above the robot at the end of the hall.

## Honesty rules
- Only measured numbers: V2V p50 0.64 s / p95 0.84 s (Dec 4, 10 turns, M4, wired earphones); cut-offs 13% → 6% (Dec 6); screen snapshot 82 ms warm, vision 0.62 s warm, pointing 13/14 gestures detected in the first live test (Dec 8, re-test pending); barge-in 5 ms VAD→silence (5/5); 11/11 interruptions stopped the bot; latency split p50: VAD silence 200, STT 185, turn 4, LLM first token 142, first sentence 36, TTS first byte 81 ms.
- Actions (Dec 9–10): agent eval 31/32 and p50 10.7 s are on generated test files, labelled so, and not yet by voice; tool turns p50 1.29 s (4 turns, was 2.20 s); per-action times are single live runs. PDF merge is marked "new" (no live number) and live search "testing" (not committed yet). Update both once measured.
- Targets are labelled as targets (filler false-cutoff ≤ 5%).
- The computer-use demo is labelled as the behaviour being built, not a recording.
