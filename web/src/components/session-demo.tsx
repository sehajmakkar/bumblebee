"use client";

import { useEffect, useRef, useState } from "react";
import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import { Check, ShieldCheck } from "lucide-react";
import { Mascot } from "./mascot";
import { displayName, useAssistant } from "./assistant-provider";

type Step =
  | { who: "you" | "bot"; text: string }
  | { who: "pause"; text: string }
  | { who: "action"; text: string; confirm?: boolean }
  | { who: "field"; text: string };

type Scene = { mode: "Talk" | "Do" | "Dictate"; app: string; steps: Step[] };

// {n} = the visitor's assistant name. Illustrative, not recorded sessions.
const scenes: Scene[] = [
  {
    mode: "Do",
    app: "Terminal",
    steps: [
      { who: "you", text: "Oye {n}, yeh error kya hai?" },
      { who: "bot", text: "Port 3000 pe pehle se ek server chal raha hai. Purana wala band kar doon?" },
      { who: "you", text: "Haan, kar do." },
      { who: "action", text: "Stopped the old server on port 3000" },
    ],
  },
  {
    mode: "Talk",
    app: "Anywhere",
    steps: [
      { who: "you", text: "{n}, matlab… woh jo" },
      { who: "pause", text: "you paused, still listening" },
      { who: "you", text: "…kal wala PDF tha na, usko dono invoices ke saath merge kar do." },
      { who: "bot", text: "Ho gaya. Merged file Desktop pe hai." },
      { who: "action", text: "Saved invoices-merged.pdf to Desktop" },
    ],
  },
  {
    mode: "Do",
    app: "Slack",
    steps: [
      { who: "you", text: "{n}, Rahul ko bol do kal milte hain." },
      { who: "bot", text: "Rahul ko “kal milte hain” bhej doon?" },
      { who: "you", text: "Ruko… “kal 11 baje” likho." },
      { who: "bot", text: "Theek hai: “kal 11 baje milte hain.” Bhej doon?" },
      { who: "you", text: "Haan, bhej do." },
      { who: "action", text: "Sent to Rahul on Slack", confirm: true },
    ],
  },
  {
    mode: "Dictate",
    app: "Gmail",
    steps: [
      { who: "you", text: "{n}, likho: kal ki review meeting 11 baje shift ho gayi hai, sorry for the late notice." },
      { who: "field", text: "Kal ki review meeting 11 baje shift ho gayi hai, sorry for the late notice." },
    ],
  },
];

const CHAR_MS = { you: 26, bot: 16 } as const;
const HOLD_MS = 650;

export function SessionDemo() {
  const { name, mascot } = useAssistant();
  const n = displayName(name);
  const reduce = useReducedMotion();
  const [sceneIdx, setSceneIdx] = useState(0);
  const [step, setStep] = useState(0);
  const [chars, setChars] = useState(0);
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);

  const scene = scenes[sceneIdx];
  const fill = (t: string) => t.replaceAll("{n}", n);

  useEffect(() => {
    clearTimeout(timer.current);
    if (reduce) {
      setStep(scene.steps.length);
      timer.current = setTimeout(() => {
        setSceneIdx((i) => (i + 1) % scenes.length);
      }, 6000);
      return () => clearTimeout(timer.current);
    }
    if (step >= scene.steps.length) {
      timer.current = setTimeout(() => {
        setSceneIdx((i) => (i + 1) % scenes.length);
        setStep(0);
        setChars(0);
      }, 2600);
      return () => clearTimeout(timer.current);
    }
    const s = scene.steps[step];
    if (s.who === "you" || s.who === "bot" || s.who === "field") {
      const full = fill(s.text).length;
      if (chars < full) {
        timer.current = setTimeout(() => setChars((c) => c + 1), s.who === "you" ? CHAR_MS.you : CHAR_MS.bot);
      } else {
        timer.current = setTimeout(() => {
          setStep((x) => x + 1);
          setChars(0);
        }, HOLD_MS);
      }
    } else {
      timer.current = setTimeout(() => {
        setStep((x) => x + 1);
        setChars(0);
      }, s.who === "pause" ? 1500 : 900);
    }
    return () => clearTimeout(timer.current);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sceneIdx, step, chars, reduce, n]);

  const current = scene.steps[step];
  const botSpeaking = current?.who === "bot";
  const listening = current?.who === "you" || current?.who === "pause";

  return (
    <div className="relative">
      <div className="rounded-[28px] bg-card p-2 shadow-[0_30px_80px_-30px_rgb(22_20_15/0.35)] ring-1 ring-line">
        {/* panel header */}
        <div className="flex items-center gap-3 rounded-[22px] bg-paper px-4 py-3">
          <Mascot id={mascot} size={40} speaking={botSpeaking} />
          <div className="min-w-0 flex-1">
            <div className="truncate text-[15px] font-medium">{n}</div>
            <div className="flex items-center gap-1.5 text-[12px] text-ink-3">
              <span
                className={`size-1.5 rounded-full ${listening ? "animate-pulse-dot bg-signal" : botSpeaking ? "bg-ink" : "bg-ink-3"}`}
              />
              {listening ? "listening" : botSpeaking ? "speaking" : "ready"}
            </div>
          </div>
          <div className="flex gap-1.5 font-mono text-[11px]">
            <span className="rounded-full bg-ink px-2.5 py-1 text-paper">{scene.mode}</span>
            <span className="rounded-full px-2.5 py-1 text-ink-2 ring-1 ring-line">{scene.app}</span>
          </div>
        </div>

        {/* transcript */}
        <div className="flex h-[340px] flex-col justify-end gap-2.5 overflow-hidden px-3 pb-3 pt-4 sm:h-[320px]">
          <AnimatePresence mode="popLayout" initial={false}>
            {scene.steps.slice(0, reduce ? scene.steps.length : step + 1).map((s, i) => {
              const isCurrent = !reduce && i === step;
              const text = fill(s.text);
              const shown = isCurrent && s.who !== "action" && s.who !== "pause" ? text.slice(0, chars) : text;
              return (
                <motion.div
                  key={`${sceneIdx}-${i}`}
                  layout
                  initial={{ opacity: 0, y: 8 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0 }}
                  transition={{ duration: 0.25 }}
                >
                  <Line step={s} text={shown} typing={isCurrent} />
                </motion.div>
              );
            })}
          </AnimatePresence>
        </div>
      </div>

      {/* scene dots */}
      <div className="mt-4 flex justify-center gap-1.5" aria-hidden>
        {scenes.map((_, i) => (
          <span
            key={i}
            className={`h-1 rounded-full transition-all ${i === sceneIdx ? "w-6 bg-ink" : "w-1.5 bg-ink/20"}`}
          />
        ))}
      </div>
      <p className="sr-only">
        An example session: you speak Hinglish, the assistant answers and acts on your Mac.
      </p>
    </div>
  );
}

function Line({ step, text, typing }: { step: Step; text: string; typing: boolean }) {
  const caret = typing ? <span className="ml-0.5 inline-block h-4 w-[2px] translate-y-0.5 animate-pulse bg-current" /> : null;
  switch (step.who) {
    case "you":
      return (
        <div className="ml-auto max-w-[85%] rounded-2xl rounded-br-md bg-ink px-4 py-2.5 text-[15px] leading-snug text-paper">
          {text}
          {caret}
        </div>
      );
    case "bot":
      return (
        <div className="max-w-[85%] font-serif text-[21px] italic leading-snug">
          {text}
          {caret}
        </div>
      );
    case "pause":
      return (
        <div className="ml-auto flex items-center gap-2 pr-1 font-mono text-[11px] text-signal">
          <span className="flex gap-0.5">
            {[0, 1, 2].map((d) => (
              <span key={d} className="size-1 animate-pulse-dot rounded-full bg-signal" style={{ animationDelay: `${d * 0.2}s` }} />
            ))}
          </span>
          {text}
        </div>
      );
    case "action":
      return (
        <div className="inline-flex items-center gap-2 rounded-full bg-paper px-3 py-1.5 font-mono text-[12px] text-ink-2 ring-1 ring-line">
          <span className="grid size-4 place-items-center rounded-full bg-[#1F9A62] text-white">
            <Check className="size-2.5" strokeWidth={3.5} />
          </span>
          {text}
          {step.confirm && (
            <span className="inline-flex items-center gap-1 text-ink-3">
              · <ShieldCheck className="size-3" /> you said yes
            </span>
          )}
        </div>
      );
    case "field":
      return (
        <div className="rounded-xl bg-paper p-3 ring-1 ring-line">
          <div className="mb-1.5 font-mono text-[10px] uppercase tracking-wider text-ink-3">Compose · typed by voice</div>
          <div className="text-[15px] leading-snug">
            {text}
            {caret}
          </div>
        </div>
      );
  }
}
