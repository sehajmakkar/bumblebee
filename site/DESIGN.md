# Bumblebee waitlist: design brief

## The idea in one line
A voice assistant for your Mac that **you name**, that **talks like you do** (Hinglish), and that **does the work on your screen**, asking out loud before anything it can't take back.

## Product mindset the page has to carry
1. **It's yours.** The name, the mascot and the wake word belong to the user. "Bumblebee" is only the default. Every place the page shows the name (nav, hero, wake phrase, footer wordmark) changes live when the visitor renames it, and the signup saves their pick.
2. **Voice first, computer use second.** Fast, interruptible, Hinglish voice is the core. Screen reading and actions sit on top of it.
3. **Honest numbers.** Every number on the page is measured (`docs/analysis/`) and labelled with what it measures. Planned features say "in the build" or "planned", never "works".
4. **Safe by design.** It confirms out loud before anything that sends, deletes, buys or posts. "Ruko" stops it. Text on screen is data, not orders.

## References, and what we took from each
| Reference | What we took |
|---|---|
| The Weekend Project waitlist | Cream page, icon tiles with a hand-drawn "yours" arrow, a headline with **marker-highlighted words you tap to swap**, inline icons inside the highlights |
| Iron Man helmet "suit up" | The *mechanic* only: a pill button whose panels fly apart and lock into a mascot's head. Our mascots are original. |
| Cultural principles section | A full-bleed colour block, numbered columns, line-and-dot illustrations |
| Electronic music posters | Swiss poster typography for the numbers: a giant quote, micro text columns, a barcode, a pixelated image |
| Calm stamp landing card | The waitlist CTA as a perforated stamp on a dot grid, with short notes in the margins |
| Giant wordmark footer | An oversized wordmark that fades into blur, and here it spells **the visitor's own assistant name** |
| Screenrove (Voicenotes, ElevenLabs) | Voice products keep the page quiet and let one demo do the talking |

## Look
- **Colour:** paper `#F6F2E8`, ink `#141311`, muted `#8C8579`, honey `#FFC83D` (marker, brand), ink block for principles, honey block for the poster.
- **Type:** Inter Tight 700–900 for display (tight tracking), Inter for body, Instrument Serif for the calm moments, Geist Mono for labels and numbers.
- **Motion:** springs, not fades. Everything respects `prefers-reduced-motion`.

## Sections
1. Nav: mascot + live name, links, Join.
2. Hero: icon tiles + "yours", swap headline (name · language · action), email form.
3. Marquee: the fillers it waits through ("matlab…", "woh…", "haan toh…").
4. One turn: a Hinglish exchange with the measured latency split.
5. Make it yours: name input, mascot picker, wake mode, and the suit-up assembly.
6. What it does: voice and computer-use cards, each with an honest status.
7. Principles: four rules on an ink block.
8. Poster: "Ruko." and the real numbers.
9. Waitlist stamp: dot grid, perforated stamp, form that reserves their name.
10. Footer: link columns + giant wordmark of their name.

## Components
- reactbits.dev (copied from its registry into `src/components/reactbits/`): RotatingText, CountUp, DotGrid, ScrollVelocity, GradualBlur.
- 21st.dev: its registry needs a sign-in (HTTP 403 without one). Connect the 21st MCP to pull from it.
- Built here: swap headline, mascots + suit-up, stamp card, poster, pixel mascot.
