"use client";

import { AnimatePresence, motion } from "motion/react";
import { links } from "@/config/site";
import GradualBlur from "../reactbits/GradualBlur";
import { useAssistant } from "../assistant-context";
import { Mascot } from "../mascot";

/* Link columns + an oversized wordmark that spells the visitor's own assistant name. */
export function Footer() {
  const { display, mascot } = useAssistant();
  const word = display.toLowerCase();
  // Inter Tight 900 lowercase averages ~0.56em per letter at this tracking; fit the word to the width.
  const size = `min(30vw, ${(160 / Math.max(word.length, 4)).toFixed(2)}vw)`;

  const cols: { title: string; items: { label: string; href?: string }[] }[] = [
    { title: "Product", items: [{ label: "How it feels", href: "#turn" }, { label: "Make it yours", href: "#yours" }, { label: "What it does", href: "#does" }, { label: "Rules", href: "#rules" }] },
    {
      title: "The build",
      items: [
        { label: "Follow on X", href: links.x || undefined },
        { label: "Devlog", href: links.devlog || undefined },
        { label: "Source", href: links.github || undefined },
      ],
    },
    { title: "Waitlist", items: [{ label: "Join", href: "#join" }, { label: "Mac · Apple silicon" }, { label: "Hinglish · English" }] },
  ];

  return (
    <footer className="relative overflow-hidden bg-paper pt-20">
      <div className="mx-auto grid max-w-6xl gap-10 px-5 md:grid-cols-[1.3fr_2fr]">
        <div>
          <div className="flex items-center gap-2">
            <Mascot id={mascot} size={34} instant />
            <span className="font-display text-[19px] font-extrabold tracking-tight">{display}</span>
          </div>
          <p className="mt-3 max-w-[32ch] text-[14.5px] leading-relaxed text-ink/60">A voice assistant for your Mac that talks like you do and asks before it acts.</p>
        </div>
        <div className="grid grid-cols-2 gap-8 sm:grid-cols-3">
          {cols.map((c) => (
            <div key={c.title}>
              <p className="text-[14px] font-semibold">{c.title}</p>
              <ul className="mt-3 space-y-2 text-[14px] text-ink/60">
                {c.items
                  .filter((i) => i.href !== undefined || !["Follow on X", "Devlog", "Source"].includes(i.label))
                  .map((i) => (
                    <li key={i.label}>{i.href ? <a href={i.href} className="transition hover:text-ink">{i.label}</a> : i.label}</li>
                  ))}
                {c.title === "The build" && !links.x && !links.devlog && !links.github ? <li>Built in public, Dec 2026</li> : null}
              </ul>
            </div>
          ))}
        </div>
      </div>
      <p className="mx-auto mt-14 max-w-6xl px-5 text-center text-[13px] text-ink/45">© 2026 {display}. Numbers on this page are measured, not promised.</p>

      <div className="relative mt-6 select-none" aria-hidden>
        <AnimatePresence mode="popLayout" initial={false}>
          <motion.p
            key={word}
            initial={{ y: "30%", opacity: 0, filter: "blur(12px)" }}
            animate={{ y: "0%", opacity: 1, filter: "blur(0px)" }}
            exit={{ y: "-20%", opacity: 0, filter: "blur(12px)" }}
            transition={{ type: "spring", stiffness: 160, damping: 22 }}
            className="whitespace-nowrap text-center font-display font-black leading-[0.78] tracking-[-0.07em]"
            style={{
              fontSize: size,
              background: "linear-gradient(180deg, #141311 20%, #f2a900 78%, #ffc83d 100%)",
              WebkitBackgroundClip: "text",
              backgroundClip: "text",
              color: "transparent",
              marginBottom: "-0.08em",
            }}
          >
            {word}
          </motion.p>
        </AnimatePresence>
        <GradualBlur position="bottom" target="parent" height="45%" strength={2.2} layers={6} curve="bezier" exponential opacity={1} />
      </div>
    </footer>
  );
}
