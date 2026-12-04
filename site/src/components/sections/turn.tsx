"use client";

import { motion, useInView } from "motion/react";
import { useRef } from "react";
import { numbers } from "@/config/site";
import CountUp from "../reactbits/CountUp";
import { useAssistant } from "../assistant-context";
import { Mascot } from "../mascot";

const SEG_COLORS = ["#5b574f", "#f6f2e8", "#b8b0a0", "#ffc83d", "#f2a900", "#5b8cff"];

function Waves({ live }: { live: boolean }) {
  return (
    <span className="inline-flex h-4 items-center gap-[3px]" aria-hidden>
      {[0, 1, 2, 3, 4].map((i) => (
        <span
          key={i}
          className="h-full w-[3px] origin-center rounded-full bg-current"
          style={{ animation: live ? `bars 0.9s ${i * 0.12}s ease-in-out infinite` : undefined, transform: live ? undefined : "scaleY(.3)" }}
        />
      ))}
    </span>
  );
}

export function Turn() {
  const { display, mascot } = useAssistant();
  const ref = useRef<HTMLDivElement>(null);
  const inView = useInView(ref, { once: true, margin: "-20% 0px" });
  const total = numbers.split.reduce((s, x) => s + x.ms, 0);

  const msgs = [
    {
      who: "you",
      body: (
        <>
          यार ये error क्या है? <span className="rounded bg-honey px-1 text-ink">मतलब…</span> build फिर से fail हो गया
        </>
      ),
    },
    { who: "bot", body: <>File path गलत है। मैं सही path के साथ command type कर दूँ?</> },
    { who: "you", body: <>हाँ, कर दो</> },
    { who: "bot", body: <>Done, Terminal में चला दिया।</>, chip: "typed in Terminal · after a yes" },
  ];

  return (
    <section id="turn" className="mx-auto max-w-6xl px-5 py-28">
      <div className="max-w-2xl">
        <p className="font-mono text-[12px] uppercase tracking-[0.18em] text-ink/50">How it feels</p>
        <h2 className="mt-3 font-display text-[clamp(34px,4.6vw,60px)] font-extrabold leading-[1.02] tracking-[-0.04em]">
          Talk like a friend. <span className="text-muted">Get it done like a teammate.</span>
        </h2>
      </div>

      <div ref={ref} className="mt-14 grid gap-6 lg:grid-cols-[1.1fr_1fr]">
        {/* conversation */}
        <div className="rounded-[28px] bg-white p-6 shadow-[0_30px_60px_-30px_rgba(20,19,17,.35)] ring-1 ring-ink/5 sm:p-8">
          <div className="flex items-center justify-between border-b border-line pb-4">
            <div className="flex items-center gap-2.5">
              <Mascot id={mascot} size={34} instant />
              <div>
                <p className="font-display text-[15px] font-bold leading-none">{display}</p>
                <p className="mt-1 flex items-center gap-1.5 text-[12px] text-ink/50">
                  <span className="size-1.5 rounded-full bg-emerald-500" /> listening
                </p>
              </div>
            </div>
            <span className="rounded-full bg-paper px-3 py-1 font-mono text-[11px] text-ink/60">preview of v1</span>
          </div>
          <div className="mt-5 flex flex-col gap-3">
            {msgs.map((m, i) => (
              <motion.div
                key={i}
                initial={{ opacity: 0, y: 14, scale: 0.97 }}
                animate={inView ? { opacity: 1, y: 0, scale: 1 } : {}}
                transition={{ type: "spring", stiffness: 300, damping: 26, delay: 0.25 + i * 0.7 }}
                className={m.who === "you" ? "self-end" : "self-start"}
              >
                <div
                  className={`max-w-[34ch] rounded-[20px] px-4 py-2.5 text-[16px] leading-snug ${
                    m.who === "you" ? "rounded-br-md bg-ink text-paper" : "rounded-bl-md bg-paper text-ink"
                  }`}
                >
                  {m.body}
                </div>
                {m.chip ? (
                  <p className="mt-1.5 flex items-center gap-1.5 pl-2 font-mono text-[11px] text-ink/50">
                    <span className="size-1.5 rounded-full bg-honey-deep" />
                    {m.chip}
                  </p>
                ) : null}
              </motion.div>
            ))}
          </div>
          <div className="mt-6 flex items-center gap-3 rounded-full bg-paper px-4 py-2.5 text-ink/60">
            <span className="text-honey-deep">
              <Waves live={inView} />
            </span>
            <span className="text-[13px]">Say “ruko” anytime and it stops mid-sentence.</span>
          </div>
        </div>

        {/* latency split */}
        <div className="flex flex-col justify-between rounded-[28px] bg-ink p-6 text-paper sm:p-8">
          <div>
            <p className="font-mono text-[12px] uppercase tracking-[0.18em] text-paper/50">One reply, measured</p>
            <p className="mt-4 font-display text-[clamp(64px,8vw,104px)] font-black leading-none tracking-[-0.05em]">
              <CountUp to={total} duration={1.4} startWhen={inView} />
              <span className="ml-1 text-[0.4em] font-bold tracking-[-0.02em] text-paper/60">ms</span>
            </p>
            <p className="mt-3 max-w-[36ch] text-[15px] leading-relaxed text-paper/65">
              From the moment you stop talking to the first sound back. The clock includes the pause it waits for, because you hear that pause too.
            </p>
          </div>

          <div className="mt-10">
            <div className="flex h-12 w-full overflow-hidden rounded-xl">
              {numbers.split.map((s, i) => (
                <motion.div
                  key={s.short}
                  initial={{ scaleX: 0 }}
                  animate={inView ? { scaleX: 1 } : {}}
                  transition={{ duration: 0.5, delay: 0.3 + i * 0.12, ease: [0.22, 1, 0.36, 1] }}
                  className="h-full origin-left"
                  style={{ width: `${(s.ms / total) * 100}%`, background: SEG_COLORS[i] }}
                  title={`${s.label}: ${s.ms} ms`}
                />
              ))}
            </div>
            <ul className="mt-5 grid grid-cols-2 gap-x-6 gap-y-2.5 sm:grid-cols-3">
              {numbers.split.map((s, i) => (
                <li key={s.short} className="flex items-baseline gap-2 text-[13px]">
                  <span className="size-2.5 shrink-0 translate-y-[1px] rounded-[3px] ring-1 ring-paper/20" style={{ background: SEG_COLORS[i] }} />
                  <span className="text-paper/70">{s.label}</span>
                  <span className="ml-auto font-mono text-paper">{s.ms}</span>
                </li>
              ))}
            </ul>
            <p className="mt-6 border-t border-paper/10 pt-4 font-mono text-[11px] leading-relaxed text-paper/45">
              Median turn of a live run, Dec 4 2026, M4 Mac, wired earphones. Across a 10-turn run: p50 {numbers.v2vP50} ms, p95 {numbers.v2vP95} ms.
            </p>
          </div>
        </div>
      </div>
    </section>
  );
}
