"use client";

import { useEffect, useRef, useState } from "react";
import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import { brand } from "@/config/site";
import { displayName, useAssistant } from "../assistant-provider";
import { film, setFilmName } from "./film-state";

const ease = [0.22, 1, 0.36, 1] as const;

/* ---------- Scene 01: title card ---------- */

export function TitleScene() {
  const reduce = useReducedMotion();
  return (
    <section className="relative h-svh min-h-[640px] overflow-hidden">
      {/* letterbox bars open on load */}
      <motion.div
        className="absolute inset-x-0 top-0 z-10 bg-film"
        initial={{ height: reduce ? "9svh" : "50svh" }}
        animate={{ height: "9svh" }}
        transition={{ duration: 1.8, ease, delay: 0.2 }}
      />
      <motion.div
        className="absolute inset-x-0 bottom-0 z-10 bg-film"
        initial={{ height: reduce ? "11svh" : "50svh" }}
        animate={{ height: "11svh" }}
        transition={{ duration: 1.8, ease, delay: 0.2 }}
      />

      {/* top bar */}
      <header className="absolute inset-x-0 top-0 z-20 flex h-[9svh] items-center justify-between px-6 font-mono text-[11px] uppercase tracking-[0.22em] text-mute md:px-10">
        <span className="text-[#fff4e6]">{brand.name}</span>
        <span className="hidden md:inline">A voice for your Mac</span>
        <a href="#join" className="text-[#fff4e6] transition hover:text-ember">
          Join waitlist →
        </a>
      </header>

      {/* title */}
      <div className="absolute inset-x-0 top-[17svh] z-0 flex flex-col items-center px-6 text-center">
        <motion.h1
          className="glow font-display text-[clamp(72px,14vw,216px)] font-[600] leading-[0.85] tracking-[-0.03em] [font-variation-settings:'ROND'_100]"
          initial={{ opacity: 0, filter: "blur(12px)" }}
          animate={{ opacity: 1, filter: "blur(0px)" }}
          transition={{ duration: 2.2, ease, delay: 1.2 }}
        >
          Bas bolo.
        </motion.h1>
        <motion.p
          className="subtitle mt-6 font-mono text-[11px] uppercase tracking-[0.28em] text-[#fff4e6]/80 md:text-[12px]"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ duration: 1.6, delay: 2.4 }}
        >
          Hinglish in · action out · under a second
        </motion.p>
      </div>

      <Subtitles />

      {/* bottom bar: slate */}
      <footer className="absolute inset-x-0 bottom-0 z-20 flex h-[11svh] items-center justify-between px-6 font-mono text-[10.5px] uppercase tracking-[0.22em] text-faint md:px-10">
        <span>Sc. 01 — Dusk</span>
        <Timecode />
        <span className="hidden md:inline">Scroll · time passes</span>
      </footer>
    </section>
  );
}

function Timecode() {
  const [tc, setTc] = useState("00:00:00:00");
  useEffect(() => {
    const start = performance.now();
    const id = setInterval(() => {
      const ms = performance.now() - start;
      const f = Math.floor((ms / 1000) * 24) % 24;
      const s = Math.floor(ms / 1000);
      const p = (n: number) => String(n).padStart(2, "0");
      setTc(`00:${p(Math.floor(s / 60) % 60)}:${p(s % 60)}:${p(f)}`);
    }, 1000 / 24);
    return () => clearInterval(id);
  }, []);
  return <span className="tabular-nums text-mute">{tc}</span>;
}

/* ---------- Subtitles: the demo, as film subtitles ---------- */

type Line = { who: "you" | "it"; hi: string; en: string };
const lines: Line[] = [
  { who: "you", hi: "Oye {n}, yeh error kya hai?", en: "Hey {n}, what's this error?" },
  { who: "it", hi: "Port 3000 pe pehle se server chal raha hai. Band kar doon?", en: "Something's already running on port 3000. Shall I stop it?" },
  { who: "you", hi: "Haan, kar do.", en: "Yes, do it." },
  { who: "it", hi: "Ho gaya.", en: "Done." },
  { who: "you", hi: "Achha, Rahul ko bol do kal milte hain.", en: "Okay, tell Rahul we'll meet tomorrow." },
  { who: "it", hi: "Rahul ko “kal milte hain” bhej doon?", en: "Send Rahul “see you tomorrow”?" },
  { who: "you", hi: "Bhej do.", en: "Send it." },
  { who: "it", hi: "Bhej diya.", en: "Sent." },
];

function Subtitles() {
  const { name } = useAssistant();
  const n = displayName(name);
  const [i, setI] = useState(-1);
  const reduce = useReducedMotion();

  useEffect(() => {
    // start after the title lands; each line holds long enough to read
    let idx = -1;
    let timer: ReturnType<typeof setTimeout>;
    const next = () => {
      idx = (idx + 1) % (lines.length + 1); // one beat of silence per loop
      setI(idx < lines.length ? idx : -1);
      const l = lines[idx];
      film.voice = !l ? 0 : l.who === "it" ? 1 : 0.55;
      const hold = l ? 1400 + l.hi.length * 45 : 1800;
      timer = setTimeout(() => {
        film.voice = 0;
        timer = setTimeout(next, 450);
      }, hold);
    };
    timer = setTimeout(next, reduce ? 0 : 3600);
    return () => {
      clearTimeout(timer);
      film.voice = 0;
    };
  }, [reduce]);

  const l = i >= 0 ? lines[i] : null;
  return (
    <div className="absolute inset-x-0 bottom-[14svh] z-20 flex justify-center px-6" aria-live="off">
      <AnimatePresence mode="wait">
        {l && (
          <motion.div
            key={i}
            className="subtitle max-w-3xl text-center"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.35 }}
          >
            <div className="font-mono text-[10px] uppercase tracking-[0.3em] text-faint">
              {l.who === "you" ? "You" : n}
            </div>
            <p className="mt-2 text-[clamp(20px,2.4vw,30px)] font-medium leading-snug text-[#fff4e6]">
              {l.hi.replaceAll("{n}", n)}
            </p>
            <p className="mt-1 text-[clamp(13px,1.2vw,15px)] italic text-mute">
              {l.en.replaceAll("{n}", n)}
            </p>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

/* ---------- Scene 02: name it, and see it written in the sky ---------- */

const suggestions = ["Chotu", "Jarvis", "Mitra", "Pixel", "Babloo"];

export function NameScene() {
  const { name, setName } = useAssistant();
  const ref = useRef<HTMLElement>(null);
  const [inView, setInView] = useState(false);

  useEffect(() => {
    const io = new IntersectionObserver(([e]) => setInView(e.isIntersecting), { threshold: 0.45 });
    io.observe(ref.current!);
    return () => io.disconnect();
  }, []);

  useEffect(() => {
    setFilmName(inView ? displayName(name) : "");
  }, [inView, name]);

  return (
    <section ref={ref} className="relative flex h-svh min-h-[640px] items-end px-6 pb-[12svh] md:px-10">
      <div className="pointer-events-none absolute left-6 top-8 font-mono text-[10.5px] uppercase tracking-[0.22em] text-faint md:left-10">
        Sc. 02 — Blue hour
      </div>
      <div className="w-full max-w-xl">
        <h2 className="glow font-display text-[clamp(44px,6vw,84px)] font-[800] leading-[0.9]">
          Give it a name.
        </h2>
        <p className="subtitle mt-4 max-w-md text-[17px] leading-relaxed text-mute">
          There&apos;s no fixed assistant. What you call it becomes its wake word, so you say its
          name like you&apos;d call a friend across the room.
        </p>
        <label htmlFor="assistant-name" className="sr-only">
          Your assistant&apos;s name
        </label>
        <input
          id="assistant-name"
          value={name}
          maxLength={12}
          spellCheck={false}
          autoComplete="off"
          onChange={(e) => setName(e.target.value.replace(/[^\p{L}\p{N} '-]/gu, ""))}
          className="mt-8 w-full border-b border-white/30 bg-transparent pb-3 font-display text-[clamp(40px,5vw,64px)] font-[700] leading-none text-[#fff4e6] outline-none transition placeholder:text-white/25 focus:border-ember"
          placeholder="Type a name"
        />
        <div className="mt-4 flex flex-wrap gap-x-5 gap-y-2 font-mono text-[11px] uppercase tracking-[0.18em]">
          {suggestions.map((s) => (
            <button
              key={s}
              type="button"
              onClick={() => setName(s)}
              className="text-faint transition hover:text-[#fff4e6]"
            >
              {s}
            </button>
          ))}
        </div>
      </div>
    </section>
  );
}

/* ---------- Scene 03: night, join ---------- */

export function JoinScene() {
  const { name } = useAssistant();
  const n = displayName(name);
  return (
    <section id="join" className="relative flex h-svh min-h-[640px] flex-col items-center justify-center px-6 text-center">
      <div className="absolute left-6 top-8 font-mono text-[10.5px] uppercase tracking-[0.22em] text-faint md:left-10">
        Sc. 03 — Night
      </div>
      <h2 className="glow max-w-4xl font-display text-[clamp(44px,7vw,104px)] font-[800] leading-[0.9]">
        {n} is listening soon.
      </h2>
      <p className="subtitle mt-5 font-mono text-[11px] uppercase tracking-[0.24em] text-mute">
        First builds go to the waitlist · one email, no spam
      </p>
      <JoinForm />
    </section>
  );
}

function JoinForm() {
  const { name, mascot, voice } = useAssistant();
  const [email, setEmail] = useState("");
  const [state, setState] = useState<"idle" | "sending" | "done" | "error">("idle");
  const [error, setError] = useState("");

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setState("sending");
    try {
      const res = await fetch("/api/waitlist", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ email, name: displayName(name), mascot, voice }),
      });
      if (!res.ok) throw new Error((await res.json().catch(() => ({}))).error ?? "Try again?");
      setState("done");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Try again?");
      setState("error");
    }
  }

  if (state === "done")
    return (
      <p role="status" className="subtitle mt-12 text-[20px] text-[#fff4e6]">
        You&apos;re on the list. {displayName(name)} will say hi.
      </p>
    );

  return (
    <form onSubmit={submit} className="mt-12 flex w-full max-w-lg flex-col items-center gap-4 sm:flex-row">
      <label htmlFor="email" className="sr-only">
        Email address
      </label>
      <input
        id="email"
        type="email"
        required
        autoComplete="email"
        value={email}
        onChange={(e) => setEmail(e.target.value)}
        placeholder="you@email.com"
        className="w-full flex-1 border-b border-white/30 bg-transparent py-3 text-center font-mono text-[15px] text-[#fff4e6] outline-none transition placeholder:text-white/30 focus:border-ember sm:text-left"
      />
      <button
        type="submit"
        disabled={state === "sending"}
        className="shrink-0 border border-white/40 px-6 py-3 font-mono text-[11px] uppercase tracking-[0.22em] text-[#fff4e6] backdrop-blur-sm transition hover:border-ember hover:bg-ember hover:text-film disabled:opacity-50"
      >
        {state === "sending" ? "Joining…" : "Join the waitlist →"}
      </button>
      {state === "error" && (
        <p className="w-full font-mono text-[12px] text-ember sm:absolute sm:mt-24">{error}</p>
      )}
    </form>
  );
}
