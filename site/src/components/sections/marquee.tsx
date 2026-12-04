"use client";

import ScrollVelocity from "../reactbits/ScrollVelocity";

// The fillers it waits through (Hinglish endpointing), and the things people actually say.
const fillers = "मतलब…   woh…   हाँ तो…   एक second…   क्या बोलते हैं…   basically…   ";
const asks = "ruko ruko   ·   ये error क्या है?   ·   कल शाम पाँच बजे याद दिलाना   ·   Rahul को भेज दो   ·   VS Code खोलो   ·   ";

export function Marquee() {
  return (
    <section aria-label="Things you can say" className="relative border-y border-line bg-paper-2/60 py-10">
      <p className="mb-5 text-center font-mono text-[12px] uppercase tracking-[0.18em] text-ink/50">It waits while you think. It stops when you say so.</p>
      <ScrollVelocity
        texts={[fillers, asks]}
        velocity={38}
        numCopies={6}
        fadeEdges
        className="font-display font-extrabold tracking-[-0.03em] text-ink"
        parallaxClassName="py-1"
        fontSize="clamp(28px, 4.4vw, 56px)"
        fontWeight={800}
      />
    </section>
  );
}
