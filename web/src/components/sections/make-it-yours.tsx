"use client";

import { AnimatePresence, motion } from "motion/react";
import { mascots, voices } from "@/config/site";
import { Mascot } from "../mascot";
import { displayName, useAssistant } from "../assistant-provider";

const suggestions = ["Chotu", "Jarvis", "Mitra", "Pixel", "Babloo"];

export function MakeItYours() {
  const { name, setName, mascot, setMascot, voice, setVoice } = useAssistant();
  const n = displayName(name);
  const m = mascots.find((x) => x.id === mascot)!;

  return (
    <section id="yours" className="mx-auto max-w-6xl px-5 py-24 md:py-32">
      <div className="max-w-2xl">
        <p className="font-mono text-[12px] uppercase tracking-[0.14em] text-ink-3">Make it yours</p>
        <h2 className="mt-4 font-serif text-[clamp(44px,6vw,72px)] leading-[0.95] tracking-[-0.01em]">
          Name it. <em>Then call it.</em>
        </h2>
        <p className="mt-5 text-[18px] leading-relaxed text-ink-2">
          There&apos;s no fixed assistant here. The name you pick is its wake word, so you call it
          the way you&apos;d call a friend across the room. Pick a face and a voice too. Try it:
          the rest of this page will use your choices.
        </p>
      </div>

      <div className="mt-14 grid gap-6 lg:grid-cols-[1fr_1.1fr]">
        {/* controls */}
        <div className="space-y-8 rounded-[28px] bg-card p-7 ring-1 ring-line md:p-9">
          <div>
            <label htmlFor="assistant-name" className="text-[14px] font-medium">
              Its name
            </label>
            <input
              id="assistant-name"
              value={name}
              maxLength={14}
              onChange={(e) => setName(e.target.value.replace(/[^\p{L}\p{N} '-]/gu, ""))}
              className="mt-3 w-full rounded-2xl bg-paper px-5 py-4 font-serif text-[34px] leading-none outline-none ring-1 ring-line transition focus:ring-2 focus:ring-signal"
              placeholder="Type a name"
            />
            <div className="mt-3 flex flex-wrap gap-2">
              {suggestions.map((s) => (
                <button
                  key={s}
                  type="button"
                  onClick={() => setName(s)}
                  className="rounded-full px-3 py-1 text-[13px] text-ink-2 ring-1 ring-line transition hover:bg-paper hover:text-ink"
                >
                  {s}
                </button>
              ))}
            </div>
          </div>

          <fieldset>
            <legend className="text-[14px] font-medium">Its face</legend>
            <div className="mt-3 grid grid-cols-4 gap-2.5">
              {mascots.map((x) => (
                <button
                  key={x.id}
                  type="button"
                  aria-pressed={mascot === x.id}
                  onClick={() => setMascot(x.id)}
                  className={`flex flex-col items-center gap-1.5 rounded-2xl py-3 transition ${
                    mascot === x.id ? "bg-paper ring-2 ring-ink" : "ring-1 ring-line hover:bg-paper"
                  }`}
                >
                  <Mascot id={x.id} size={52} />
                  <span className="text-[12px] text-ink-2">{x.label}</span>
                </button>
              ))}
            </div>
            <p className="mt-2.5 text-[13px] text-ink-3">Bring your own mascot: coming after launch.</p>
          </fieldset>

          <fieldset>
            <legend className="text-[14px] font-medium">Its voice</legend>
            <div className="mt-3 grid grid-cols-2 gap-2.5 sm:grid-cols-4">
              {voices.map((v) => (
                <button
                  key={v.id}
                  type="button"
                  aria-pressed={voice === v.id}
                  onClick={() => setVoice(v.id)}
                  className={`rounded-2xl px-3 py-2.5 text-left transition ${
                    voice === v.id ? "bg-ink text-paper" : "ring-1 ring-line hover:bg-paper"
                  }`}
                >
                  <div className="text-[14px] font-medium">{v.label}</div>
                  <div className={`text-[11.5px] ${voice === v.id ? "text-paper/60" : "text-ink-3"}`}>
                    {v.note}
                  </div>
                </button>
              ))}
            </div>
          </fieldset>
        </div>

        {/* preview */}
        <div
          className="relative flex min-h-[460px] flex-col items-center justify-center overflow-hidden rounded-[28px] p-8 transition-colors duration-500"
          style={{ backgroundColor: m.soft }}
        >
          <div className="absolute left-6 top-6 font-mono text-[11px] uppercase tracking-[0.14em] text-ink/50">
            Preview
          </div>
          <div className="mb-8 rounded-full bg-white/70 px-5 py-2.5 text-[15px] backdrop-blur">
            <span className="text-ink-3">You: </span>
            <span className="font-medium">“Oye {n}!”</span>
          </div>
          <AnimatePresence mode="wait">
            <motion.div
              key={mascot}
              initial={{ scale: 0.6, opacity: 0, rotate: -8 }}
              animate={{ scale: 1, opacity: 1, rotate: 0 }}
              exit={{ scale: 0.6, opacity: 0, rotate: 8 }}
              transition={{ type: "spring", stiffness: 260, damping: 18 }}
            >
              <Mascot id={mascot} size={180} speaking />
            </motion.div>
          </AnimatePresence>
          <p className="mt-8 max-w-sm text-center font-serif text-[30px] italic leading-tight">
            “Haan, bolo! Kya karna hai?”
          </p>
          <div className="mt-6 flex flex-wrap justify-center gap-2 font-mono text-[11.5px]">
            <span className="rounded-full bg-white/70 px-3 py-1">wake word: “{n.toLowerCase()}”</span>
            <span className="rounded-full bg-white/70 px-3 py-1">voice: {voice}</span>
            <span className="rounded-full bg-white/70 px-3 py-1">hotkey: ⌃⌥Space</span>
          </div>
        </div>
      </div>
    </section>
  );
}
