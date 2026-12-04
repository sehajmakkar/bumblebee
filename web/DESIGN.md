# Waitlist page: concept and workflow (v2)

v1 was a template: cream paper, serif headline, cards in a grid, the same moves as every AI-startup page. It's been thrown away. Its copy and product thinking carry over; its look doesn't.

## The concept: a short film, not a landing page
The whole page is one cinematic shot: **a landscape at dusk drawn entirely in characters**, full screen, alive. Scrolling is time passing: dusk, blue hour, night. The words sit on top of the film like title cards and subtitles.

The idea underneath: **this product turns your voice into text and action**. So the art is made of letters, and when the assistant listens, the sound literally becomes letters: a waveform rolls across the horizon and the glyphs it passes turn into Hinglish (Devanagari + Latin).

## Signature moments
1. **Title card:** "Bas bolo." over the ASCII dusk. The sun breathes, the clouds drift, the grass moves. The mouse tilts the camera a little.
2. **Subtitles:** the demo conversation plays as film subtitles in the lower third (Hinglish line, small English translation under it). No chat bubbles, no app mockup.
3. **Your name in the sky:** type a name for your assistant and it's written into the ASCII sky, glyph by glyph. That name becomes its wake word.
4. **Voice:** the waveform across the horizon is the assistant listening and speaking. The latency numbers appear as film-style captions.
5. **Credits:** the page ends at night, stars out, with a credits roll: the real stack (voice, brain, speech) and the build days, then the waitlist field.

## Art direction
- **Medium:** a WebGL shader draws a procedural scene (sky, sun, clouds, three mountain ridges, a grass field, stars), then converts it to characters in the same pass: each cell takes the scene's colour and brightness and picks a glyph from a ramp. Real-time, 60 fps, no images or video to load.
- **Glyph ramps:** Latin ` .·:-=+*#%@` for the land; Devanagari `ं । क ग ह ब ध ॐ` where the voice wave passes and inside the user's name.
- **Palette = time of day:** dusk (ember orange, rose, deep violet) → blue hour (indigo, cyan haze) → night (ink blue, white stars). No brand colour; the light is the colour.
- **Type:** Doto (dot-matrix) for the big title cards, so the type is made of the same grid as the art. Martian Mono for labels and credits. Instrument Sans for subtitles and short body copy. Anek Devanagari for Hindi.
- **Cinema details:** letterbox bars that open on load, film grain, a vignette, slow easing (nothing snaps), subtitles with a soft shadow.
- **Restraint:** one sentence per screen. No cards, no icon grids, no "features" section.

## Workflow (what changed)
1. **Concept before sections.** One idea, written down, before any layout.
2. **Build the signature visual first** (the shader hero) and get a yes on it before anything else.
3. **Then the scenes**, one at a time, each checked in the browser at desktop and mobile.
4. **References for craft, not layout:** 21st.dev ASCII Art category (dithered landscapes, ASCII portraits), Ghostty's animated ASCII ghost, ertdfgcvb's ASCII playground. The landscape is procedural and ours, not copied from any of them.
5. Performance budget: the shader holds 60 fps on an M-series Mac. It drops to 30 fps on weak GPUs and shows a still frame with `prefers-reduced-motion`.

## Kept from v1
The product thinking: it's yours (name, mascot, voice), Talk · Do · Dictate, Hinglish both ways, asks before it acts, measured numbers only. Copy and numbers live in `src/config/site.ts`.
