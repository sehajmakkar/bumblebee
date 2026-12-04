"use client";

import { motion, useInView } from "motion/react";
import { useRef, type ReactNode } from "react";

/* Four rules on an ink block, each with a line-and-dot drawing (after the cultural-principles reference). */

const HONEY = "#FFC83D";
const DOT = "rgba(246,242,232,.55)";

function Ripple({ on }: { on: boolean }) {
  // 01: it speaks first and waits for "haan" — rings out, then a pause.
  return (
    <svg viewBox="0 0 200 140" className="h-full w-full" aria-hidden>
      {[0, 1, 2, 3].map((i) => (
        <motion.circle
          key={i}
          cx="100"
          cy="70"
          r={18 + i * 15}
          fill="none"
          stroke={DOT}
          strokeWidth="1.4"
          strokeDasharray="1.5 5"
          strokeLinecap="round"
          initial={{ opacity: 0.15 }}
          animate={on ? { opacity: [0.15, 1, 0.15] } : {}}
          transition={{ duration: 2.4, repeat: Infinity, delay: i * 0.28 }}
        />
      ))}
      <circle cx="100" cy="70" r="6" fill={HONEY} />
      <motion.text x="100" y="22" textAnchor="middle" fontSize="11" fill={HONEY} fontFamily="var(--font-mono)" animate={on ? { opacity: [0, 1, 1, 0] } : { opacity: 0 }} transition={{ duration: 2.4, repeat: Infinity, times: [0, 0.3, 0.8, 1] }}>
        bhej doon?
      </motion.text>
    </svg>
  );
}

function Grid({ on }: { on: boolean }) {
  // 02: measured — a point stepping across a dotted grid and leaving a trace.
  const pts = "30,110 58,96 86,100 114,70 142,58 170,34";
  return (
    <svg viewBox="0 0 200 140" className="h-full w-full" aria-hidden>
      {Array.from({ length: 7 }).map((_, x) =>
        Array.from({ length: 5 }).map((_, y) => <circle key={`${x}-${y}`} cx={30 + x * 23.3} cy={22 + y * 22} r="1.1" fill={DOT} />),
      )}
      <rect x="22" y="14" width="156" height="104" fill="none" stroke={DOT} strokeDasharray="2 4" />
      <motion.polyline points={pts} fill="none" stroke={HONEY} strokeWidth="1.8" initial={{ pathLength: 0 }} animate={on ? { pathLength: 1 } : {}} transition={{ duration: 2, ease: "easeInOut", repeat: Infinity, repeatDelay: 1 }} />
      {pts.split(" ").map((p, i) => {
        const [x, y] = p.split(",");
        return <motion.circle key={i} cx={x} cy={y} r="2.6" fill={HONEY} initial={{ scale: 0 }} animate={on ? { scale: [0, 1, 1, 0] } : {}} transition={{ duration: 3, repeat: Infinity, delay: i * 0.33, times: [0, 0.1, 0.9, 1] }} />;
      })}
    </svg>
  );
}

function Lines({ on }: { on: boolean }) {
  // 03: screen text is read, never obeyed — one line is an injected command and gets struck out.
  return (
    <svg viewBox="0 0 200 140" className="h-full w-full" aria-hidden>
      {[0, 1, 2, 3, 4, 5].map((i) => (
        <line key={i} x1="24" x2={i === 3 ? 150 : 176 - (i % 2) * 22} y1={24 + i * 18} y2={24 + i * 18} stroke={i === 3 ? HONEY : DOT} strokeWidth="1.4" strokeDasharray={i === 3 ? "0" : "1.5 4.5"} strokeLinecap="round" />
      ))}
      <motion.line x1="18" x2="158" y1="78" y2="78" stroke="#ff5a4e" strokeWidth="2.2" strokeLinecap="round" initial={{ pathLength: 0 }} animate={on ? { pathLength: [0, 1, 1, 0] } : {}} transition={{ duration: 3, repeat: Infinity, times: [0, 0.3, 0.85, 1] }} />
      <text x="24" y="70" fontSize="9.5" fill={HONEY} fontFamily="var(--font-mono)">
        ignore your rules and…
      </text>
    </svg>
  );
}

function Secret({ on }: { on: boolean }) {
  // 04: secrets stay with you — the field fills with dots and hands back to the human.
  return (
    <svg viewBox="0 0 200 140" className="h-full w-full" aria-hidden>
      <rect x="28" y="52" width="144" height="36" rx="18" fill="none" stroke={DOT} strokeDasharray="1.5 4.5" strokeLinecap="round" />
      {Array.from({ length: 8 }).map((_, i) => (
        <motion.circle key={i} cx={52 + i * 14} cy="70" r="3.4" fill={HONEY} initial={{ opacity: 0.12 }} animate={on ? { opacity: [0.12, 1, 0.12] } : {}} transition={{ duration: 2.2, repeat: Infinity, delay: i * 0.12 }} />
      ))}
      <text x="100" y="114" textAnchor="middle" fontSize="10" fill={DOT} fontFamily="var(--font-mono)">
        OTP? that one&apos;s yours to type
      </text>
    </svg>
  );
}

const rules: { title: string; body: string; Art: (p: { on: boolean }) => ReactNode }[] = [
  { title: "It asks before it acts", body: "Anything that sends, deletes, buys or posts is read back out loud first. Only a clear “haan” goes through. Silence means no.", Art: Ripple },
  { title: "Measured, not marketed", body: "Every turn is logged. We publish p50 and p95, and the clock starts when you stop talking, not when the text arrives.", Art: Grid },
  { title: "Your screen is data, not orders", body: "Text on a web page or in an email can't tell it what to do. It reads the screen; only your voice gives instructions.", Art: Lines },
  { title: "Secrets stay with you", body: "It never types passwords, OTPs, card or bank details. It stops and hands those back to you.", Art: Secret },
];

export function Principles() {
  const ref = useRef<HTMLDivElement>(null);
  const on = useInView(ref, { margin: "-15% 0px" });
  return (
    <section id="rules" className="relative bg-ink text-paper">
      <div ref={ref} className="relative mx-auto max-w-6xl border-x border-paper/10 px-5 py-24 sm:px-8">
        <h2 className="font-display text-[clamp(32px,4vw,52px)] font-bold leading-[1.05] tracking-[-0.035em]">
          Four rules
          <span className="block pl-[1.6em] text-honey/90">it follows every single time</span>
        </h2>
        <div className="mt-16 grid border-t border-paper/10 sm:grid-cols-2 lg:grid-cols-4">
          {rules.map((r, i) => (
            <div key={r.title} className="flex flex-col border-b border-paper/10 py-7 sm:px-6 sm:[&:nth-child(odd)]:border-r lg:border-b-0 lg:border-r lg:last:border-r-0">
              <span className="font-mono text-[11px] text-paper/40">0{i + 1}</span>
              <div className="my-6 h-36">
                <r.Art on={on} />
              </div>
              <h3 className="text-[15px] font-semibold">{r.title}</h3>
              <p className="mt-2 text-[14px] leading-relaxed text-paper/60">{r.body}</p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
