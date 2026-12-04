"use client";

import { motion } from "motion/react";
import DotGrid from "../reactbits/DotGrid";
import { useAssistant } from "../assistant-context";
import { Mascot } from "../mascot";
import { WaitlistForm } from "../waitlist-form";

/* The waitlist as a perforated stamp on a dot grid, with quiet notes in the margins (calm-stamp reference). */
export function Join() {
  const { display, mascot } = useAssistant();
  return (
    <section id="join" className="relative overflow-hidden border-y border-line bg-[#fbf8f1]">
      <div className="absolute inset-0">
        <DotGrid dotSize={3} gap={26} baseColor="#d9d0bc" activeColor="#f2a900" proximity={120} />
      </div>

      <div className="pointer-events-none relative mx-auto grid min-h-[760px] max-w-6xl grid-rows-[auto_1fr_auto] px-5 py-14 lg:min-h-[820px]">
        <p className="max-w-[230px] text-[15px] leading-snug text-ink/80">Pick a name. Say it. Start talking.</p>

        <div className="flex items-center justify-center py-10">
          <motion.div
            initial={{ rotate: -4, y: 40, opacity: 0 }}
            whileInView={{ rotate: -1.5, y: 0, opacity: 1 }}
            viewport={{ once: true, margin: "-15% 0px" }}
            transition={{ type: "spring", stiffness: 140, damping: 16 }}
            whileHover={{ rotate: 0, scale: 1.01 }}
            className="pointer-events-auto drop-shadow-[0_30px_40px_rgba(120,80,0,.25)]"
          >
            <div className="stamp-x">
              <div className="stamp relative w-[min(92vw,430px)] overflow-hidden bg-[linear-gradient(180deg,#fff3c8_0%,#ffd45c_42%,#f5a623_100%)] px-7 pb-12 pt-12 text-center sm:px-10">
                {/* clouds */}
                <div className="pointer-events-none absolute -bottom-10 -left-10 size-44 rounded-full bg-white/70 blur-2xl" />
                <div className="pointer-events-none absolute -bottom-14 right-0 size-52 rounded-full bg-white/60 blur-2xl" />
                <div className="pointer-events-none absolute left-1/3 top-0 size-36 rounded-full bg-white/50 blur-3xl" />
                <div className="pointer-events-none absolute inset-3 border border-ink/10" />

                <div className="relative">
                  <div className="mx-auto grid size-16 place-items-center rounded-2xl bg-white/70 shadow-[0_8px_18px_-8px_rgba(20,19,17,.4)] backdrop-blur">
                    <Mascot id={mascot} size={52} blink />
                  </div>
                  <h2 className="mt-6 font-serif text-[clamp(36px,5vw,48px)] leading-[1.02] tracking-[-0.01em] text-ink">
                    Name it now.
                    <br />
                    Talk to it soon.
                  </h2>
                  <p className="mx-auto mt-4 max-w-[30ch] text-[14.5px] leading-relaxed text-ink/70">
                    Join the waitlist and we&apos;ll keep <b className="text-ink">{display}</b> for you. Early builds go out in waves, Mac first.
                  </p>
                  <div className="mt-7 flex justify-center">
                    <WaitlistForm tone="honey" id="join-form" />
                  </div>
                </div>
              </div>
            </div>
          </motion.div>
        </div>

        <p className="max-w-[260px] justify-self-end text-right text-[15px] leading-snug text-ink/80">No setup call. Mac with Apple silicon. Hinglish and English from day one.</p>
      </div>
    </section>
  );
}
