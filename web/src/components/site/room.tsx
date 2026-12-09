"use client";

// The pieces every room of the museum shares: the wall, the glass, the reveal
// and the room title.

import { motion, useReducedMotion } from "motion/react";
import { useWide } from "../use-wide";

export const EASE = [0.16, 1, 0.3, 1] as const;
// Black marble (Nero Marquina) for the dark rooms: globals.css `.marble-wall`.
export const WALL = "marble-wall";
// A pane of glass over the black marble.
export const GLASS = "rounded-[24px] border border-white/[0.09] bg-[#0d0e10]/70 shadow-[inset_0_1px_0_rgb(255_255_255/0.06)] backdrop-blur-md";

// One short fade as a piece scrolls in. No blur; on phones no stagger either.
export function Reveal({ children, className, delay = 0 }: { children: React.ReactNode; className?: string; delay?: number }) {
  const reduce = useReducedMotion();
  const wide = useWide();
  return (
    <motion.div
      className={className}
      initial={reduce ? false : { opacity: 0, y: 12 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: "-40px" }}
      transition={{ duration: wide ? 0.6 : 0.35, ease: EASE, delay: wide ? delay : 0 }}
    >
      {children}
    </motion.div>
  );
}

// "Room III" + a two-tone title like the hero: the first half bright, the
// second half dimmed (white/50 on dark, ink/40 on stone).
export function Room({
  id,
  no,
  name,
  title,
  accent,
  children,
  light = false,
}: {
  id: string;
  no: string;
  name: string;
  title: string;
  accent: string;
  children?: React.ReactNode;
  light?: boolean;
}) {
  return (
    <Reveal>
      <div id={id} className="scroll-mt-16">
        <p className={`flex items-center gap-3 font-mono text-[11.5px] uppercase tracking-[0.2em] ${light ? "text-ink/55" : "text-fg-3"}`}>
          <span>Room {no}</span>
          <span className={`h-px w-8 ${light ? "bg-ink/25" : "bg-white/20"}`} />
          <span>{name}</span>
        </p>
        <h2 className={`mt-5 max-w-4xl text-[clamp(34px,4.6vw,64px)] font-medium leading-[1.02] tracking-[-0.04em] ${light ? "text-ink" : ""}`}>
          {title}{" "}
          <span className={light ? "text-ink/40" : "text-white/50"}>
            {accent}
          </span>
        </h2>
        {children && <div className={`mt-5 max-w-2xl text-[16.5px] leading-relaxed ${light ? "text-ink/70" : "text-fg-2"}`}>{children}</div>}
      </div>
    </Reveal>
  );
}
