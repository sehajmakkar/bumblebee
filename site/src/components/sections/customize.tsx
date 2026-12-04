"use client";

import { AnimatePresence, motion } from "motion/react";
import { useEffect, useRef, useState } from "react";
import { mascots, nameIdeas, type MascotId } from "@/config/site";
import { MAX_NAME, useAssistant, type WakeMode } from "../assistant-context";
import { IconMic, IconPen, IconSparkle } from "../icons";
import { Mascot, type MascotState } from "../mascot";

const PILL_TEXT: Record<MascotId, string> = { bee: "#141311", owl: "#141311", cat: "#F6F2E8", bot: "#141311" };

const wakeModes: { id: WakeMode; label: string }[] = [
  { id: "name", label: "Say its name" },
  { id: "hotkey", label: "Hotkey ⌃⌥Space" },
  { id: "both", label: "Both" },
];

export function Customize() {
  const { name, setName, display, mascot, setMascot, wake, setWake } = useAssistant();
  const [state, setState] = useState<MascotState>("pill");
  const awake = state === "head";
  const first = useRef(true);

  // Switching mascots while awake folds it back into the pill and suits up again.
  useEffect(() => {
    if (first.current) {
      first.current = false;
      return;
    }
    if (!awake) return;
    setState("pill");
    const t = setTimeout(() => setState("head"), 520);
    return () => clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [mascot]);

  const wakeLine =
    wake === "hotkey" ? "Press ⌃⌥Space, then talk." : wake === "name" ? `Say “${display}”, then talk.` : `Say “${display}”, or press ⌃⌥Space.`;

  return (
    <section id="yours" className="relative overflow-hidden bg-paper-2/70 py-28">
      <div className="mx-auto max-w-6xl px-5">
        <div className="max-w-2xl">
          <p className="font-mono text-[12px] uppercase tracking-[0.18em] text-ink/50">Make it yours</p>
          <h2 className="mt-3 font-display text-[clamp(34px,4.6vw,60px)] font-extrabold leading-[1.02] tracking-[-0.04em]">
            Bumblebee is only the default.{" "}
            <span className="text-muted">Name it, give it a face, and choose how you wake it.</span>
          </h2>
        </div>

        <div className="mt-14 grid gap-6 lg:grid-cols-[1fr_1.05fr]">
          {/* controls */}
          <div className="flex flex-col gap-8 rounded-[28px] bg-paper p-6 ring-1 ring-line sm:p-8">
            <div>
              <label htmlFor="assistant-name" className="flex items-center gap-2 text-[13px] font-medium text-ink/60">
                <IconPen className="size-4" /> What will you call it?
              </label>
              <div className="mt-3 flex items-center rounded-2xl bg-white px-4 ring-1 ring-ink/10 focus-within:ring-2 focus-within:ring-ink">
                <input
                  id="assistant-name"
                  value={name}
                  maxLength={MAX_NAME}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="Bumblebee"
                  className="w-full bg-transparent py-3.5 font-display text-[30px] font-extrabold tracking-[-0.03em] outline-none placeholder:text-ink/25"
                />
                <span className="font-mono text-[11px] text-ink/40">
                  {name.length}/{MAX_NAME}
                </span>
              </div>
              <div className="mt-3 flex flex-wrap gap-1.5">
                {nameIdeas.map((n) => (
                  <button
                    key={n}
                    type="button"
                    onClick={() => setName(n)}
                    className={`rounded-full px-3 py-1 text-[13px] transition ${display === n ? "bg-ink text-paper" : "bg-white text-ink/70 ring-1 ring-ink/10 hover:text-ink"}`}
                  >
                    {n}
                  </button>
                ))}
              </div>
            </div>

            <div>
              <p className="flex items-center gap-2 text-[13px] font-medium text-ink/60">
                <IconSparkle className="size-4" /> Who shows up when you call?
              </p>
              <div className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-4">
                {mascots.map((m) => (
                  <button
                    key={m.id}
                    type="button"
                    onClick={() => setMascot(m.id)}
                    aria-pressed={mascot === m.id}
                    className={`group flex flex-col items-center rounded-2xl px-2 pb-3 pt-2 text-center transition ${
                      mascot === m.id ? "bg-white shadow-[0_10px_24px_-14px_rgba(20,19,17,.6)] ring-2 ring-ink" : "bg-white/60 ring-1 ring-ink/10 hover:bg-white"
                    }`}
                  >
                    <motion.span whileHover={{ rotate: [-4, 4, 0], transition: { duration: 0.4 } }}>
                      <Mascot id={m.id} size={64} instant />
                    </motion.span>
                    <span className="mt-1 text-[14px] font-semibold">{m.label}</span>
                    <span className="text-[11.5px] leading-tight text-ink/50">{m.blurb}</span>
                  </button>
                ))}
              </div>
              <p className="mt-2 text-[12px] text-ink/45">More mascots, and your own, after launch.</p>
            </div>

            <div>
              <p className="flex items-center gap-2 text-[13px] font-medium text-ink/60">
                <IconMic className="size-4" /> How do you wake it?
              </p>
              <div className="mt-3 inline-flex rounded-full bg-white p-1 ring-1 ring-ink/10">
                {wakeModes.map((w) => (
                  <button key={w.id} type="button" onClick={() => setWake(w.id)} className="relative rounded-full px-3.5 py-1.5 text-[13px]">
                    {wake === w.id ? <motion.span layoutId="wake-pill" className="absolute inset-0 rounded-full bg-ink" transition={{ type: "spring", stiffness: 500, damping: 36 }} /> : null}
                    <span className={`relative ${wake === w.id ? "text-paper" : "text-ink/70"}`}>{w.label}</span>
                  </button>
                ))}
              </div>
            </div>
          </div>

          {/* stage: the suit-up */}
          <div
            className="relative flex min-h-[520px] flex-col overflow-hidden rounded-[28px] bg-[#fbf8f1] ring-1 ring-line"
            style={{ backgroundImage: "radial-gradient(#d8cfbb 1.2px, transparent 1.2px)", backgroundSize: "22px 22px" }}
          >
            <div className="flex items-center justify-between px-6 pt-5 font-mono text-[11px] uppercase tracking-[0.16em] text-ink/45">
              <span>preview</span>
              <span>{awake ? "awake" : "asleep"}</span>
            </div>

            <div className="relative flex flex-1 flex-col items-center justify-center">
              <button
                type="button"
                onClick={() => setState(awake ? "pill" : "head")}
                aria-label={awake ? `Put ${display} to sleep` : `Wake ${display}`}
                className="relative cursor-pointer rounded-[40px] outline-none focus-visible:ring-2 focus-visible:ring-ink"
              >
                <motion.div animate={{ y: awake ? [0, -6, 0] : 0 }} transition={awake ? { duration: 3.2, repeat: Infinity, ease: "easeInOut", delay: 0.8 } : {}}>
                  <Mascot id={mascot} size={230} state={state} eyesOn={awake} blink={awake} className="drop-shadow-[0_24px_30px_rgba(20,19,17,.22)]" />
                </motion.div>
                <AnimatePresence>
                  {!awake ? (
                    <motion.span
                      key="label"
                      initial={{ opacity: 0, scale: 0.9 }}
                      animate={{ opacity: 1, scale: 1, transition: { delay: 0.25 } }}
                      exit={{ opacity: 0, scale: 1.2, filter: "blur(6px)", transition: { duration: 0.18 } }}
                      className="pointer-events-none absolute left-1/2 top-[55%] max-w-[150px] -translate-x-1/2 -translate-y-1/2 truncate whitespace-nowrap font-display text-[19px] font-extrabold tracking-[-0.02em]"
                      style={{ color: PILL_TEXT[mascot] }}
                    >
                      wake {display.toLowerCase()}
                    </motion.span>
                  ) : null}
                </AnimatePresence>
              </button>

              <AnimatePresence>
                {awake ? (
                  <motion.div
                    initial={{ opacity: 0, y: 12, scale: 0.9 }}
                    animate={{ opacity: 1, y: 0, scale: 1, transition: { delay: 0.75, type: "spring", stiffness: 300, damping: 22 } }}
                    exit={{ opacity: 0, y: 8, transition: { duration: 0.15 } }}
                    className="mt-2 rounded-[18px] rounded-tl-md bg-white px-4 py-2.5 text-[17px] shadow-[0_10px_24px_-12px_rgba(20,19,17,.35)] ring-1 ring-ink/5"
                  >
                    हाँ बोलो, मैं <b>{display}</b> हूँ।
                  </motion.div>
                ) : (
                  <motion.p key="tap" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="mt-2 text-[13px] text-ink/50">
                    Tap to suit up
                  </motion.p>
                )}
              </AnimatePresence>
            </div>

            <dl className="grid gap-px border-t border-line bg-line sm:grid-cols-3">
              {[
                ["Wake", wakeLine],
                ["Dictation", `Hold fn and talk. ${display} types it wherever your cursor is.`],
                ["Everywhere", `The menu bar, the voice and every reply answer to ${display}.`],
              ].map(([k, v]) => (
                <div key={k} className="bg-[#fbf8f1] px-5 py-4">
                  <dt className="font-mono text-[11px] uppercase tracking-[0.16em] text-ink/45">{k}</dt>
                  <dd className="mt-1.5 text-[14px] leading-snug text-ink/80">{v}</dd>
                </div>
              ))}
            </dl>
          </div>
        </div>
      </div>
    </section>
  );
}
