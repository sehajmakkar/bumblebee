"use client";

// The site as a museum: each section is a room, each feature an exhibit with an
// ivory label and one measured number. Old marble on the walls, the new voice
// features drawn live over it (waveforms, a pointer circle, a scan line).

import Image, { type StaticImageData } from "next/image";
import { motion, useInView, useReducedMotion } from "motion/react";
import { ArrowRight, Check, Hand, Lock, Volume2, X } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import {
  GlassAccordion,
  GlassAccordionContent,
  GlassAccordionItem,
  GlassAccordionTrigger,
} from "@/components/liquid-glass/glass-accordion";
import { GlassSlideToConfirm } from "@/components/liquid-glass/glass-slide-to-confirm";
import { brand, exhibits, faqs, measured } from "@/config/site";
import bust from "@/assets/marble/bust-voice.jpg";
import hall from "@/assets/marble/hall.jpg";
import handPoint from "@/assets/marble/hand-point.jpg";
import handStop from "@/assets/marble/hand-stop.jpg";
import robotLook from "@/assets/marble/robot-look.jpg";
import scales from "@/assets/marble/scales.jpg";
import texture from "@/assets/marble/texture.jpg";
import thinker from "@/assets/marble/thinker.jpg";
import { displayName, useAssistant } from "../assistant-provider";
import { Logo } from "./hero";
import { Wallpaper } from "./wallpaper";
import { WaitlistForm } from "./waitlist-form";

const EASE = [0.16, 1, 0.3, 1] as const;
const MARBLE = `url(${texture.src})`;

/* ---------------- shared pieces ---------------- */

function Reveal({ children, className, delay = 0 }: { children: React.ReactNode; className?: string; delay?: number }) {
  const reduce = useReducedMotion();
  return (
    <motion.div
      className={className}
      initial={reduce ? false : { opacity: 0, y: 28, filter: "blur(10px)" }}
      whileInView={{ opacity: 1, y: 0, filter: "blur(0px)" }}
      viewport={{ once: true, margin: "-80px" }}
      transition={{ duration: 0.9, ease: EASE, delay }}
    >
      {children}
    </motion.div>
  );
}

// "Room III" + a title whose second half is serif italic: Apple sans for the
// product, the old museum voice for the accent.
function Room({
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
          <span className={`font-serif text-[1.08em] font-normal italic tracking-[-0.01em] ${light ? "text-ink/55" : "text-stone-2/70"}`}>
            {accent}
          </span>
        </h2>
        {children && <div className={`mt-5 max-w-2xl text-[16.5px] leading-relaxed ${light ? "text-ink/70" : "text-fg-2"}`}>{children}</div>}
      </div>
    </Reveal>
  );
}

// The ivory exhibit label that sits on every piece.
function Plaque({ no, title, line, stat, statNote, isNew, compact, className = "" }: {
  no: string;
  title: string;
  line: string;
  stat?: string;
  statNote?: string;
  isNew?: boolean;
  compact?: boolean;
  className?: string;
}) {
  // Small pieces get a one-line label so the stone stays visible; the full
  // sentence slides up on hover.
  if (compact)
    return (
      <div className={`w-fit max-w-full rounded-[3px] bg-stone px-3 py-2 text-ink shadow-[0_1px_0_rgb(255_255_255/0.6)_inset,0_12px_30px_rgb(0_0_0/0.45)] ${className}`}>
        <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1 whitespace-nowrap">
          <span className="font-mono text-[9.5px] uppercase tracking-[0.16em] text-ink/45 max-sm:hidden">No. {no}</span>
          <span className="font-serif text-[17px] leading-none sm:text-[19px]">{title}</span>
          {isNew && <span className="rounded-full bg-ink px-1.5 py-px font-mono text-[8.5px] uppercase tracking-[0.14em] text-stone">New</span>}
          {stat && <span className="font-mono text-[12.5px] tracking-tight sm:ml-auto sm:pl-1 sm:text-[13px]">{stat}</span>}
        </div>
        <div className="grid grid-rows-[0fr] transition-[grid-template-rows] duration-500 ease-[cubic-bezier(.16,1,.3,1)] group-hover:grid-rows-[1fr] group-focus:grid-rows-[1fr]">
          <div className="overflow-hidden">
            <div className="max-w-[260px] pt-1.5 text-[12px] leading-snug text-ink/65">
              {line}
              {statNote && <span className="text-ink/45"> · {statNote}</span>}
            </div>
          </div>
        </div>
      </div>
    );
  return (
    <div className={`w-[min(100%,300px)] rounded-[3px] bg-stone px-4 py-3.5 text-ink shadow-[0_1px_0_rgb(255_255_255/0.6)_inset,0_12px_30px_rgb(0_0_0/0.45)] ${className}`}>
      <div className="flex items-center justify-between font-mono text-[10px] uppercase tracking-[0.18em] text-ink/50">
        <span>No. {no}</span>
        {isNew && <span className="rounded-full bg-ink px-1.5 py-px text-[9px] tracking-[0.14em] text-stone">New</span>}
      </div>
      <div className="mt-1 font-serif text-[22px] leading-none">{title}</div>
      <div className="mt-1 text-[12.5px] leading-snug text-ink/65 max-sm:hidden">{line}</div>
      {stat && (
        <div className="mt-2.5 flex items-baseline gap-2 border-t border-ink/15 pt-2">
          <span className="font-mono text-[17px] tracking-tight">{stat}</span>
          <span className="text-[11px] leading-tight text-ink/55">{statNote}</span>
        </div>
      )}
    </div>
  );
}

/* ---------------- Room I · the collection (bento) ---------------- */

type Live = "wave" | "circle" | "flat" | "scan" | "hold" | "none";
type Piece = {
  img: StaticImageData;
  alt: string;
  span: string;
  pos?: string;
  live: Live;
  plaque: React.ComponentProps<typeof Plaque>;
};

const pieces: Piece[] = [
  {
    img: bust,
    alt: "A marble bust mid-sentence, a thin breath of sound leaving its lips",
    span: "col-span-2 row-span-2",
    pos: "object-[50%_30%]",
    live: "wave",
    plaque: { no: "1", title: "The Speaker", line: "Answers in Hinglish, out loud, before you've looked away.", stat: measured.v2vP50, statNote: "voice-to-voice, p50" },
  },
  {
    img: handPoint,
    alt: "A marble hand pointing at the screen of a marble Macintosh",
    span: "col-span-2",
    pos: "object-[50%_45%]",
    live: "circle",
    plaque: { no: "2", title: "The Pointer", line: "Circle it and say “ye”. It knows what you meant.", stat: exhibits.pointing.value, statNote: "gestures detected, first live test", isNew: true },
  },
  {
    img: handStop,
    alt: "A raised marble palm",
    span: "",
    live: "flat",
    plaque: { no: "3", title: "Ruko", line: "Talk over it and it stops.", stat: measured.bargeIn, statNote: "to silence" },
  },
  {
    img: robotLook,
    alt: "A marble robot leaning in to study a marble computer",
    span: "",
    live: "scan",
    plaque: { no: "4", title: "The Look", line: "Reads the window under your pointer.", stat: exhibits.vision.value, statNote: "vision, warm" },
  },
  {
    img: thinker,
    alt: "A seated marble figure, mid-thought",
    span: "",
    pos: "object-[50%_35%]",
    live: "hold",
    plaque: { no: "5", title: "The Pause", line: "Waits through “matlab…”.", stat: exhibits.cutoffs.value, statNote: "cut-offs" },
  },
  {
    img: scales,
    alt: "Marble balance scales weighing an envelope against a speech bubble",
    span: "",
    live: "none",
    plaque: { no: "6", title: "The Scales", line: "Anything that sends, deletes or buys waits for your “haan”." },
  },
];

export function Collection() {
  return (
    <section className="relative py-24 md:py-32">
      <div className="mx-auto max-w-[1320px] px-5 md:px-[4vw]">
        <Room id="collection" no="I" name="The collection" title="Six pieces of one agent." accent="All of them listening.">
          Each piece below is a part of {brand.name} that runs on a Mac today. Hover one to see it at work. The numbers come
          from logged turns, not slides.
        </Room>

        <div className="mt-14 grid auto-rows-[190px] grid-cols-2 gap-3 sm:auto-rows-[240px] lg:auto-rows-[290px] lg:grid-cols-4">
          {pieces.map((p, i) => (
            <Reveal key={p.plaque.no} delay={0.05 * i} className={p.span}>
              <Exhibit piece={p} />
            </Reveal>
          ))}
          <Reveal delay={0.3} className="col-span-2">
            <Studio />
          </Reveal>
        </div>
      </div>
    </section>
  );
}

function Exhibit({ piece }: { piece: Piece }) {
  const { hex } = useAssistant();
  const ref = useRef<HTMLDivElement>(null);
  const [on, setOn] = useState(false);
  const big = piece.span.includes("row-span-2");
  const move = (e: React.PointerEvent) => {
    const r = ref.current!.getBoundingClientRect();
    ref.current!.style.setProperty("--x", `${e.clientX - r.left}px`);
    ref.current!.style.setProperty("--y", `${e.clientY - r.top}px`);
  };
  return (
    <div
      ref={ref}
      onPointerMove={move}
      onPointerEnter={() => setOn(true)}
      onPointerLeave={() => setOn(false)}
      onFocus={() => setOn(true)}
      onBlur={() => setOn(false)}
      tabIndex={0}
      className="group relative h-full overflow-hidden rounded-[22px] bg-wall outline-none ring-white/30 focus-visible:ring-2"
    >
      <Image
        src={piece.img}
        alt={piece.alt}
        placeholder="blur"
        fill
        sizes={big ? "(min-width:1024px) 50vw, 100vw" : "(min-width:1024px) 25vw, 50vw"}
        className={`object-cover ${piece.pos ?? ""} transition-transform duration-[1400ms] ease-[cubic-bezier(.16,1,.3,1)] group-hover:scale-[1.045]`}
      />
      {/* gallery light that follows the visitor */}
      <div className="pointer-events-none absolute inset-0 opacity-0 transition-opacity duration-500 group-hover:opacity-100 [background:radial-gradient(420px_circle_at_var(--x)_var(--y),rgb(255_255_255/0.13),transparent_60%)]" />
      <div className="pointer-events-none absolute inset-0 bg-[linear-gradient(0deg,rgb(10_11_13/0.8),rgb(10_11_13/0)_48%)]" />
      <LiveLayer kind={piece.live} on={on} hex={hex} />
      <div className={`absolute bottom-3 left-3 right-3 ${big ? "md:bottom-5 md:left-5" : ""}`}>
        <Plaque {...piece.plaque} compact={!big} />
      </div>
    </div>
  );
}

// What the marble does once it's switched on. Drawn in the visitor's cursor colour.
function LiveLayer({ kind, on, hex }: { kind: Live; on: boolean; hex: string }) {
  const reduce = useReducedMotion();
  if (kind === "none") return null;
  const show = on ? "opacity-100" : "opacity-0";
  if (kind === "wave")
    return (
      <div className={`pointer-events-none absolute right-[8%] top-[24%] flex h-16 items-center gap-[3px] transition-opacity duration-500 ${show}`}>
        {Array.from({ length: 18 }, (_, i) => (
          <span
            key={i}
            className="w-[3px] rounded-full"
            style={{
              background: hex,
              height: `${20 + 60 * Math.abs(Math.sin(i * 1.7))}%`,
              animation: reduce ? undefined : `bar ${0.7 + (i % 5) * 0.13}s ease-in-out ${i * 0.05}s infinite alternate`,
              opacity: 1 - i * 0.04,
            }}
          />
        ))}
      </div>
    );
  if (kind === "circle")
    return (
      <svg viewBox="0 0 300 200" preserveAspectRatio="none" className="pointer-events-none absolute inset-0 size-full">
        <motion.path
          d="M196 58 C 236 44, 268 70, 262 104 C 256 138, 214 150, 186 136 C 160 122, 156 82, 184 62 C 194 55, 206 52, 214 54"
          fill="none"
          stroke={hex}
          strokeWidth={2.4}
          strokeLinecap="round"
          vectorEffect="non-scaling-stroke"
          initial={false}
          animate={{ pathLength: on ? 1 : 0, opacity: on ? 1 : 0 }}
          transition={{ duration: reduce ? 0 : 0.9, ease: EASE }}
        />
      </svg>
    );
  if (kind === "flat")
    return (
      <svg viewBox="0 0 200 40" className={`pointer-events-none absolute inset-x-[10%] top-[16%] h-10 w-[80%] transition-opacity duration-500 ${show}`}>
        <motion.path
          fill="none"
          stroke={hex}
          strokeWidth={1.8}
          strokeLinecap="round"
          initial={false}
          animate={{
            d: on
              ? "M0 20 L40 20 L50 20 L60 20 L70 20 L80 20 L90 20 L100 20 L110 20 L120 20 L200 20"
              : "M0 20 L40 20 L50 6 L60 34 L70 10 L80 30 L90 4 L100 36 L110 14 L120 20 L200 20",
          }}
          transition={{ duration: reduce ? 0 : 0.35, delay: on ? 0.45 : 0 }}
        />
      </svg>
    );
  if (kind === "scan")
    return (
      <div className={`pointer-events-none absolute inset-0 overflow-hidden transition-opacity duration-500 ${show}`}>
        <div
          className="absolute inset-x-0 h-24"
          style={{
            background: `linear-gradient(180deg, transparent, ${hex}33 70%, ${hex})`,
            backgroundSize: "100% 100%",
            animation: reduce ? undefined : "scan 2.2s cubic-bezier(.6,0,.4,1) infinite",
          }}
        />
      </div>
    );
  // hold: three dots that wait instead of cutting in
  return (
    <div className={`pointer-events-none absolute left-1/2 top-[14%] flex -translate-x-1/2 items-center gap-2 rounded-full bg-black/45 px-3 py-1.5 backdrop-blur-md transition-opacity duration-500 ${show}`}>
      <span className="font-mono text-[10.5px] text-white/70">matlab</span>
      {[0, 1, 2].map((i) => (
        <span key={i} className="size-1.5 rounded-full" style={{ background: hex, animation: reduce ? undefined : `blink 1.2s ${i * 0.2}s infinite` }} />
      ))}
      <span className="font-mono text-[10.5px]" style={{ color: hex }}>hold</span>
    </div>
  );
}

// The one tile that isn't finished: an unpolished marble slab, honestly labelled.
function Studio() {
  return (
    <div className="relative h-full overflow-hidden rounded-[22px] bg-stone text-ink" style={{ backgroundImage: MARBLE, backgroundSize: "cover" }}>
      <div className="absolute inset-0 bg-[linear-gradient(110deg,rgb(236_232_225/0.92),rgb(236_232_225/0.55))]" />
      <div className="relative flex h-full flex-col p-5 md:p-7">
        <div className="flex items-center justify-between font-mono text-[10.5px] uppercase tracking-[0.18em] text-ink/55">
          <span>No. 7 · in the studio</span>
          <span className="flex items-center gap-1.5">
            <span className="size-1.5 animate-pulse rounded-full bg-ink/60" /> being carved
          </span>
        </div>
        <div className="mt-auto">
          <div className="font-serif text-[clamp(30px,3.2vw,46px)] leading-[0.95]">
            Actions, <span className="italic text-ink/55">next.</span>
          </div>
          <p className="mt-3 max-w-md text-[14px] leading-relaxed text-ink/70">
            Open the app, find the file, merge the PDFs you pointed at, send the message once you&apos;ve said “haan”. Six
            tasks, each with an eval, before it ships.
          </p>
        </div>
      </div>
    </div>
  );
}

/* ---------------- Room II · pointing (interactive) ---------------- */

type TermLine = { id: string; text: React.ReactNode; plain: string; answer: string; weight: number };
const termLines: TermLine[] = [
  { id: "cmd", plain: "npm run dev", text: <><span className="text-[#8fd3ff]">~/code/shop</span> <span className="text-white/40">$</span> npm run dev</>, weight: 1, answer: "Ye dev server start karne ki command hai. Server chala, par port 3000 pe start nahi ho paya." },
  { id: "pkg", plain: "> shop@0.1.0 dev", text: <span className="text-white/45">&gt; shop@0.1.0 dev</span>, weight: 0, answer: "Ye bas package ka naam aur script hai. Asli baat neeche wali error mein hai." },
  { id: "next", plain: "> next dev", text: <span className="text-white/45">&gt; next dev</span>, weight: 0, answer: "Next.js ka development server. Isme kuch galat nahi, problem neeche hai." },
  { id: "err", plain: "Error: listen EADDRINUSE: address already in use :::3000", text: <span className="text-[#ff8a7a]">Error: listen EADDRINUSE: address already in use :::3000</span>, weight: 3, answer: "Port 3000 pe pehle se ek server chal raha hai. Purana band karoon, ya isse 3001 pe chala doon?" },
  { id: "at", plain: "at Server.setupListenHandle [as _listen2] (node:net:1908:16)", text: <span className="pl-4 text-white/40">at Server.setupListenHandle [as _listen2] (node:net:1908:16)</span>, weight: 2, answer: "Ye Node ka stack trace hai, isme fix karne ko kuch nahi. Asli error upar hai: port 3000 busy hai." },
];
const SCREEN_ANSWER = "Iss window mein Next.js ka dev server fail hua hai, kyunki port 3000 pehle se busy hai. Purana process band karoon?";

type Pointed = { gesture: "circle" | "dwell"; size?: string; ms: number; lines: TermLine[] };

export function Pointing() {
  const { name, hex } = useAssistant();
  const n = displayName(name);
  const box = useRef<HTMLDivElement>(null);
  const lineRefs = useRef<Record<string, HTMLDivElement | null>>({});
  const [path, setPath] = useState<[number, number][]>([]);
  const [drawing, setDrawing] = useState(false);
  const [pointed, setPointed] = useState<Pointed | null>(null);
  const started = useRef(0);
  const dwell = useRef<{ id: string; t: number; timer?: ReturnType<typeof setTimeout> } | null>(null);

  const local = (e: React.PointerEvent): [number, number] => {
    const r = box.current!.getBoundingClientRect();
    return [e.clientX - r.left, e.clientY - r.top];
  };

  const linesIn = useCallback((x0: number, y0: number, x1: number, y1: number) => {
    const r = box.current!.getBoundingClientRect();
    return termLines.filter((l) => {
      const el = lineRefs.current[l.id];
      if (!el) return false;
      const b = el.getBoundingClientRect();
      const top = b.top - r.top;
      const bottom = b.bottom - r.top;
      const left = b.left - r.left;
      // a line counts when the circle covers a good part of its height
      const overlap = Math.min(bottom, y1) - Math.max(top, y0);
      return overlap > (bottom - top) * 0.45 && x1 > left && x0 < left + el.scrollWidth;
    });
  }, []);

  const clearDwell = () => {
    if (dwell.current?.timer) clearTimeout(dwell.current.timer);
    dwell.current = null;
  };

  const down = (e: React.PointerEvent) => {
    e.currentTarget.setPointerCapture(e.pointerId);
    clearDwell();
    started.current = performance.now();
    setDrawing(true);
    setPath([local(e)]);
  };
  const move = (e: React.PointerEvent) => {
    const p = local(e);
    if (drawing) {
      setPath((old) => [...old, p]);
      return;
    }
    if (e.pointerType !== "mouse") return;
    // dwell: rest on one line for 700 ms
    const hit = linesIn(p[0], p[1] - 1, p[0] + 1, p[1] + 1)[0];
    if (hit?.id === dwell.current?.id) return;
    clearDwell();
    if (!hit) return;
    const t = performance.now();
    dwell.current = {
      id: hit.id,
      t,
      timer: setTimeout(() => setPointed({ gesture: "dwell", ms: Math.round(performance.now() - t), lines: [hit] }), 700),
    };
  };
  const up = () => {
    if (!drawing) return;
    setDrawing(false);
    const xs = path.map((p) => p[0]);
    const ys = path.map((p) => p[1]);
    const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
    if (path.length < 6 || x1 - x0 < 24 || y1 - y0 < 10) {
      setPath([]);
      return;
    }
    setPointed({
      gesture: "circle",
      size: `${Math.round(x1 - x0)}×${Math.round(y1 - y0)} px`,
      ms: Math.round(performance.now() - started.current),
      lines: linesIn(x0, y0, x1, y1),
    });
  };

  useEffect(() => () => clearDwell(), []);

  const main = pointed?.lines.slice().sort((a, b) => b.weight - a.weight)[0];
  const answer = pointed ? (main ? main.answer : SCREEN_ANSWER) : null;
  const d = path.length ? `M${path.map((p) => p.join(" ")).join(" L")}` : "";

  return (
    <section className="relative overflow-hidden text-ink" style={{ backgroundImage: MARBLE, backgroundSize: "cover", backgroundPosition: "center" }}>
      <div className="absolute inset-0 bg-[linear-gradient(180deg,rgb(236_232_225/0.86),rgb(236_232_225/0.72)_50%,rgb(236_232_225/0.9))]" />
      <div className="relative mx-auto grid max-w-[1320px] gap-12 px-5 py-24 md:px-[4vw] md:py-32 lg:grid-cols-[0.85fr_1.15fr] lg:items-center [&>*]:min-w-0">
        <div>
          <Room id="pointing" no="II" name="Pointing" title="Point at it." accent="Then just say “ye”." light>
            You don&apos;t read the error out loud. Circle it with your mouse, or rest the cursor on it, and ask. {n} reads the
            text under the circle, a file in Finder, or a crop of the screen, and treats that as what you meant.
          </Room>
          <Reveal delay={0.1}>
            <ul className="mt-8 space-y-2.5 text-[14px] text-ink/70">
              {[
                ["Circle", "a loop drawn around anything, in any app"],
                ["Dwell", "rest the cursor on one line for a moment"],
                ["No circle hit", "it asks about the whole window instead"],
              ].map(([k, v]) => (
                <li key={k} className="flex gap-3">
                  <span className="w-[108px] shrink-0 font-mono text-[11.5px] uppercase tracking-wider text-ink/50">{k}</span>
                  <span>{v}</span>
                </li>
              ))}
            </ul>
            <p className="mt-8 font-mono text-[11.5px] uppercase tracking-[0.14em] text-ink/45">
              {exhibits.pointing.value} {exhibits.pointing.note} · {exhibits.pointing.when}
            </p>
          </Reveal>
        </div>

        <Reveal delay={0.1}>
          <div className="relative">
            <p className="mb-3 flex items-center gap-2 font-mono text-[11.5px] uppercase tracking-[0.16em] text-ink/55">
              <span className="size-1.5 rounded-full" style={{ background: hex }} /> Try it: circle a line
            </p>
            {/* An Apple-style Terminal window on a marble plinth */}
            <div className="overflow-hidden rounded-[14px] bg-[#1c1c1e] shadow-[0_40px_80px_-20px_rgb(26_25_23/0.55),0_0_0_0.5px_rgb(0_0_0/0.6)]">
              <div className="flex h-9 items-center gap-2 border-b border-white/[0.06] bg-[#2a2a2c] px-3.5">
                {["#ff5f57", "#febc2e", "#28c840"].map((c) => (
                  <span key={c} className="size-3 rounded-full" style={{ background: c }} />
                ))}
                <span className="flex-1 text-center text-[12px] text-white/50">shop — zsh — 96×24</span>
                <span className="w-12" />
              </div>
              <div
                ref={box}
                onPointerDown={down}
                onPointerMove={move}
                onPointerUp={up}
                onPointerCancel={up}
                onPointerLeave={clearDwell}
                className="relative cursor-crosshair touch-none select-none px-4 py-5 font-mono text-[12px] leading-[2] text-white/85 sm:text-[13px]"
              >
                {termLines.map((l) => {
                  const hot = pointed?.lines.some((p) => p.id === l.id);
                  return (
                    <div
                      key={l.id}
                      ref={(el) => {
                        lineRefs.current[l.id] = el;
                      }}
                      className="w-fit max-w-full truncate rounded-sm px-1 transition-colors duration-300"
                      style={hot ? { background: `${hex}26` } : undefined}
                    >
                      {l.text}
                    </div>
                  );
                })}
                <div className="px-1">
                  <span className="text-[#8fd3ff]">~/code/shop</span> <span className="text-white/40">$</span>{" "}
                  <span className="inline-block h-[1.1em] w-[0.55em] translate-y-[0.2em] animate-[blink_1.1s_steps(1)_infinite] bg-white/70" />
                </div>
                <svg className="pointer-events-none absolute inset-0 size-full overflow-visible">
                  {d && <path d={d} fill="none" stroke={hex} strokeWidth={2.5} strokeLinecap="round" strokeLinejoin="round" style={{ filter: `drop-shadow(0 0 6px ${hex}88)` }} />}
                </svg>
              </div>
            </div>

            {/* What the agent got, and what it says */}
            <div className="mt-4 min-h-[148px] rounded-[14px] bg-ink/[0.92] p-4 font-mono text-[12px] leading-relaxed text-white/80 shadow-[0_20px_40px_-20px_rgb(26_25_23/0.5)]">
              {pointed ? (
                <motion.div key={JSON.stringify(pointed)} initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.4, ease: EASE }}>
                  <TraceRow k="gesture">
                    {pointed.gesture}
                    {pointed.size && ` · ${pointed.size}`} · {pointed.ms} ms
                  </TraceRow>
                  <TraceRow k="pointed:">
                    {pointed.lines.length ? (
                      <span className="text-white">“{pointed.lines.map((l) => l.plain).join(" ⏎ ")}”</span>
                    ) : (
                      <span className="text-white/60">nothing under the circle → look at the whole window</span>
                    )}
                  </TraceRow>
                  <TraceRow k="you">“ye kya hai?”</TraceRow>
                  <TraceRow k={n.toLowerCase()} color={hex}>
                    <span className="font-sans text-[14px]" style={{ color: hex }}>
                      {answer}
                    </span>
                  </TraceRow>
                </motion.div>
              ) : (
                <div className="flex h-full min-h-[116px] items-center justify-center text-center text-white/45">
                  <span>
                    Draw a loop around the red line<span className="pointer-coarse:hidden">, or rest your cursor on one</span>.
                  </span>
                </div>
              )}
            </div>
          </div>
        </Reveal>
      </div>
    </section>
  );
}

function TraceRow({ k, children, color }: { k: string; children: React.ReactNode; color?: string }) {
  return (
    <div className="flex gap-3 py-0.5">
      <span className="w-[72px] shrink-0 text-white/40" style={color ? { color } : undefined}>
        {k}
      </span>
      <span className="min-w-0 break-words">{children}</span>
    </div>
  );
}

/* ---------------- Room III · the temple (architecture) ---------------- */

const wings = [
  { k: "Screen context", v: exhibits.snapshot.value, d: "app, window, selection, accessibility tree" },
  { k: "Vision", v: exhibits.vision.value, d: "the window under your pointer, on ask" },
  { k: "Pointing", v: "30 Hz", d: "cursor tracker, circle and dwell reader" },
];

export function Temple() {
  const ref = useRef<HTMLDivElement>(null);
  const seen = useInView(ref, { once: true, margin: "-120px" });
  const reduce = useReducedMotion();
  const total = measured.split.reduce((a, s) => a + s.ms, 0);
  const tones = ["#e9e5de", "#ddd8cf", "#d1cbc1", "#c5beb3", "#b9b2a6", "#ada598"];
  return (
    <section className="relative overflow-hidden py-24 md:py-32">
      <div className="pointer-events-none absolute inset-x-0 top-0 h-[70%] bg-[radial-gradient(60%_60%_at_50%_0%,rgb(255_255_255/0.07),transparent)]" />
      <div className="relative mx-auto max-w-[1320px] px-5 md:px-[4vw]">
        <Room id="architecture" no="III" name="Architecture" title="One spoken turn," accent="built like a temple.">
          Six stages hold up every answer. Everything streams: the transcript is ready while the turn check runs, the first
          sentence goes to speech before the rest is written, and the screen is read off to the side, never in the way.
        </Room>

        <div ref={ref} className="mx-auto mt-16 max-w-[980px]">
          {/* pediment */}
          <motion.div
            initial={reduce ? false : { opacity: 0, y: -24 }}
            animate={seen ? { opacity: 1, y: 0 } : undefined}
            transition={{ duration: 0.9, ease: EASE, delay: 0.7 }}
            className="relative mx-auto"
          >
            <div
              className="relative flex aspect-[980/200] items-end sm:aspect-[980/120] justify-center pb-[2.2%] text-ink"
              style={{ clipPath: "polygon(50% 0, 100% 100%, 0 100%)", backgroundImage: MARBLE, backgroundSize: "cover" }}
            >
              <div className="absolute inset-0 bg-stone/40" />
              <span className="relative font-serif text-[clamp(12px,2.4vw,26px)] tracking-[0.14em] sm:tracking-[0.18em] [text-shadow:0_1px_0_rgb(255_255_255/0.7)]">
                VOICE · TO · VOICE {measured.v2vP50.replace(" ", " ")}
              </span>
            </div>
            <div className="relative h-[clamp(22px,3.4vw,38px)] text-ink" style={{ backgroundImage: MARBLE, backgroundSize: "cover" }}>
              <div className="absolute inset-0 flex items-center justify-center bg-stone-2/60 font-mono text-[clamp(8px,1vw,11px)] uppercase tracking-[0.22em] text-ink/60">
                p50 · p95 {measured.v2vP95}<span className="max-sm:hidden"> · {measured.when}</span>
              </div>
            </div>
          </motion.div>

          {/* columns */}
          <div className="grid grid-cols-6 gap-[3.5%] px-[3%]">
            {measured.split.map((s, i) => (
              <div key={s.id} className="flex flex-col items-center">
                <motion.div
                  className="relative w-full origin-bottom"
                  initial={reduce ? false : { scaleY: 0, opacity: 0 }}
                  animate={seen ? { scaleY: 1, opacity: 1 } : undefined}
                  transition={{ duration: 0.8, ease: EASE, delay: 0.08 * i }}
                >
                  <div className="mx-[-12%] h-[clamp(10px,1.4vw,16px)] rounded-[2px]" style={{ backgroundImage: MARBLE, backgroundSize: "400% auto", backgroundPosition: `${i * 20}% 0` }} />
                  <div
                    className="relative mx-[6%] flex h-[clamp(200px,30vw,340px)] items-center justify-center overflow-hidden"
                    style={{ backgroundImage: MARBLE, backgroundSize: "auto 140%", backgroundPosition: `${i * 17}% 50%` }}
                  >
                    {/* flutes */}
                    <div className="absolute inset-0 bg-[repeating-linear-gradient(90deg,rgb(0_0_0/0.13)_0,rgb(255_255_255/0.08)_18%,rgb(0_0_0/0.13)_33.3%)]" />
                    <div className="absolute inset-0 bg-[linear-gradient(90deg,rgb(0_0_0/0.3),transparent_30%,transparent_65%,rgb(0_0_0/0.35))]" />
                    <span className="relative font-mono text-[clamp(11px,1.5vw,17px)] text-ink [writing-mode:vertical-rl] [text-shadow:0_1px_0_rgb(255_255_255/0.6)] rotate-180">
                      {s.ms} ms
                    </span>
                  </div>
                  <div className="mx-[-8%] h-[clamp(8px,1.1vw,12px)] rounded-[2px]" style={{ backgroundImage: MARBLE, backgroundSize: "400% auto", backgroundPosition: `${i * 20}% 100%` }} />
                </motion.div>
                <div className="mt-3 text-center">
                  <div className="text-[clamp(10.5px,1.2vw,14px)] font-medium leading-tight">{s.label}</div>
                  <div className="mt-0.5 hidden text-[12px] leading-tight text-fg-3 sm:block">{s.sub}</div>
                </div>
              </div>
            ))}
          </div>

          {/* stylobate: the floor is the time, each slab as wide as its stage */}
          <div className="mt-5">
            <div className="flex h-9 overflow-hidden rounded-[3px] text-ink">
              {measured.split.map((s, i) => (
                <motion.div
                  key={s.id}
                  className="flex items-center justify-center overflow-hidden border-r border-ink/15 font-mono text-[10.5px] last:border-r-0"
                  style={{ flexGrow: s.ms, flexBasis: 0, background: tones[i] }}
                  initial={reduce ? false : { opacity: 0 }}
                  animate={seen ? { opacity: 1 } : undefined}
                  transition={{ delay: 0.6 + 0.06 * i }}
                  title={`${s.label} · ${s.ms} ms`}
                >
                  {s.ms >= 80 && s.ms}
                </motion.div>
              ))}
            </div>
            <div className="mx-[-1.5%] mt-[3px] h-3 rounded-[2px] shadow-[inset_0_-6px_8px_rgb(0_0_0/0.25)]" style={{ backgroundImage: MARBLE, backgroundSize: "cover", backgroundPosition: "30% 40%" }} />
            <div
              className="mx-[-3%] mt-[3px] flex h-8 items-center justify-center rounded-[2px] font-mono text-[10.5px] uppercase tracking-[0.24em] text-ink/60 shadow-[inset_0_-10px_14px_rgb(0_0_0/0.3)]"
              style={{ backgroundImage: MARBLE, backgroundSize: "cover", backgroundPosition: "70% 60%" }}
            >
              {total} ms · Apple VPIO · Pipecat · macOS
            </div>
          </div>

          {/* wings: off the critical path */}
          <div className="mt-12 grid gap-3 sm:grid-cols-3">
            {wings.map((w, i) => (
              <Reveal key={w.k} delay={0.08 * i}>
                <div className="h-full rounded-[18px] border border-dashed border-white/15 bg-white/[0.02] p-5">
                  <div className="font-mono text-[10.5px] uppercase tracking-[0.18em] text-fg-3">Wing · off the critical path</div>
                  <div className="mt-3 flex items-baseline justify-between gap-3">
                    <span className="font-serif text-[24px] leading-none">{w.k}</span>
                    <span className="font-mono text-[15px] text-stone-2">{w.v}</span>
                  </div>
                  <p className="mt-2 text-[13.5px] leading-snug text-fg-3">{w.d}</p>
                </div>
              </Reveal>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}

/* ---------------- Room IV · the tablets (listening) ---------------- */

export function Tablets() {
  return (
    <section className="relative py-24 md:py-32">
      <div className="mx-auto max-w-[1320px] px-5 md:px-[4vw]">
        <div className="grid gap-10 lg:grid-cols-[1fr_1.35fr] lg:items-end [&>*]:min-w-0">
          <Room id="listening" no="IV" name="Listening" title="It waits through “matlab…”" accent="and stops when you talk.">
            Indian speech pauses mid-thought on fillers. A plain silence timer cuts you off there. {brand.name} treats a pause
            after “matlab”, “woh” or “haan toh” as a hold, and your voice over its own as a stop.
          </Room>
          <Reveal className="relative hidden aspect-[3/2] overflow-hidden rounded-[22px] lg:block">
            <Image src={thinker} alt="A seated marble figure, mid-thought" placeholder="blur" fill sizes="45vw" className="object-cover object-[50%_18%]" />
            <div className="absolute inset-0 bg-[linear-gradient(90deg,#0a0b0d,transparent_45%)]" />
          </Reveal>
        </div>

        <div className="mt-12 grid gap-4 md:grid-cols-2">
          <Reveal className="h-full">
            <Tablet title="Endpointing" stat={exhibits.cutoffs.value} note={`${exhibits.cutoffs.note} · ${exhibits.cutoffs.when}`}>
              <Inscribed
                rows={[{ who: "you", segs: [[0, 30, "Rahul ko bol de"], [42, 56, "matlab…", true], [66, 96, "kal 11 baje milte hain"]] }]}
                marks={[
                  { at: 36, label: "hold", hot: false },
                  { at: 61, label: "hold", hot: false },
                  { at: 98, label: "end of turn", hot: true },
                ]}
              />
            </Tablet>
          </Reveal>
          <Reveal delay={0.08} className="h-full">
            <Tablet title="Barge-in" stat={measured.bargeIn} note={`speech start → silence · ${measured.interruptions} interruptions stopped it`}>
              <Inscribed
                rows={[
                  { who: "agent", segs: [[0, 62, "Port 3000 pe pehle se ek server…", false, true]] },
                  { who: "you", segs: [[60, 74, "ruko"]] },
                ]}
                marks={[{ at: 62, label: "flushed", hot: true }]}
              />
            </Tablet>
          </Reveal>
        </div>
      </div>
    </section>
  );
}

function Tablet({ title, stat, note, children }: { title: string; stat: string; note: string; children: React.ReactNode }) {
  return (
    <div className="relative h-full overflow-hidden rounded-t-[120px] rounded-b-[14px] text-ink sm:rounded-t-[200px]" style={{ backgroundImage: MARBLE, backgroundSize: "cover" }}>
      <div className="absolute inset-0 bg-stone/55" />
      <div className="relative flex h-full flex-col px-6 pb-6 pt-16 sm:px-9 sm:pt-20">
        <div className="text-center font-serif text-[clamp(28px,3vw,40px)] leading-none tracking-[0.04em] [text-shadow:0_1px_0_rgb(255_255_255/0.7)]">{title}</div>
        <div className="mb-8 mt-8">{children}</div>
        <div className="mt-auto flex items-baseline gap-3 border-t border-ink/15 pt-5">
          <span className="font-mono text-[26px] tracking-tight">{stat}</span>
          <span className="text-[12.5px] leading-snug text-ink/60">{note}</span>
        </div>
      </div>
    </div>
  );
}

type Seg = [from: number, to: number, text: string, filler?: boolean, bot?: boolean];
function Inscribed({ rows, marks }: { rows: { who: string; segs: Seg[] }[]; marks: { at: number; label: string; hot: boolean }[] }) {
  return (
    <div className="relative pb-7">
      <div className="space-y-3">
        {rows.map((r) => (
          <div key={r.who} className="flex items-center gap-3">
            <span className="w-[44px] shrink-0 text-right font-mono text-[10.5px] uppercase tracking-wider text-ink/50">{r.who}</span>
            <div className="relative h-9 flex-1 rounded-md bg-ink/[0.07] shadow-[inset_0_1px_3px_rgb(0_0_0/0.18)]">
              {r.segs.map(([a, b, text, filler, bot]) => (
                <div
                  key={text}
                  className={`absolute inset-y-1 flex items-center overflow-hidden rounded px-2 text-[12px] ${filler ? "border border-dashed border-ink/35 text-ink/55" : bot ? "bg-ink text-stone" : "bg-white/70 text-ink"}`}
                  style={{ left: `${a}%`, width: `${b - a}%` }}
                >
                  <span className="truncate">{text}</span>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
      {marks.map((m) => (
        <div key={m.label + m.at} className="absolute bottom-0 top-0" style={{ left: `calc(56px + (100% - 56px) * ${m.at / 100})` }}>
          <div className={`h-[calc(100%-22px)] w-px ${m.hot ? "bg-ink" : "bg-ink/25"}`} />
          <span className={`absolute bottom-0 whitespace-nowrap font-mono text-[10.5px] ${m.at > 90 ? "right-0" : "-translate-x-1/2"} ${m.hot ? "text-ink" : "text-ink/50"}`}>
            {m.label}
          </span>
        </div>
      ))}
    </div>
  );
}

/* ---------------- Room V · the staircase (computer use) ---------------- */

const tiers = [
  { n: "I", title: "Native", sub: "AppleScript, app APIs", note: "Fast and exact. Reminders, Calendar, Finder.", code: 'tell app "Reminders" to make…' },
  { n: "II", title: "Accessibility", sub: "the AX tree", note: "Presses real buttons by role and label.", code: 'AXButton "Send" → AXPress' },
  { n: "III", title: "Browser", sub: "your Chrome, over CDP", note: "Your logins, DOM-level clicks.", code: "get_by_role('button', name='Post')" },
  { n: "IV", title: "Vision", sub: "screenshot + model", note: "Last, when nothing else sees the control.", code: "click(412, 388) · unsure → ask" },
];

export function Staircase() {
  const { name } = useAssistant();
  const n = displayName(name);
  return (
    <section className="relative py-24 md:py-32">
      <div className="mx-auto max-w-[1320px] px-5 md:px-[4vw]">
        <Room id="hands" no="V" name="Computer use · in the studio" title="Cheapest reliable path first." accent="Pixels last.">
          A screenshot agent clicks where it thinks a button is. {n} asks the app first, then the accessibility tree, then the
          browser, and only falls back to vision when nothing else can see the control. The executor is being built now.
        </Room>

        {/* steps: each tier one stone higher, and one step costlier */}
        <div className="mt-16 grid items-end gap-2 sm:grid-cols-4">
          {tiers.map((t, i) => (
            <Reveal key={t.n} delay={0.08 * i}>
              <div
                className="relative flex flex-col overflow-hidden rounded-t-[6px] text-ink max-sm:ml-[var(--m)] sm:h-[var(--h)]"
                style={{ ["--h" as string]: `${244 + i * 52}px`, ["--m" as string]: `${i * 14}px`, backgroundImage: MARBLE, backgroundSize: "260% auto", backgroundPosition: `${i * 30}% ${i * 20}%` }}
              >
                <div className="absolute inset-0 bg-[linear-gradient(180deg,rgb(236_232_225/0.55),rgb(236_232_225/0.78))]" />
                <div className="absolute inset-x-0 top-0 h-1.5 bg-white/70" />
                <div className="relative flex h-full flex-col p-5">
                  <div className="flex items-baseline justify-between">
                    <span className="font-serif text-[30px] leading-none">{t.n}</span>
                    <span className="font-mono text-[10px] uppercase tracking-[0.16em] text-ink/45">{i === 0 ? "cheapest" : i === 3 ? "last resort" : ""}</span>
                  </div>
                  <div className="mt-4 text-[18px] font-medium tracking-tight">{t.title}</div>
                  <div className="text-[12.5px] text-ink/55">{t.sub}</div>
                  <p className="mt-2 text-[13.5px] leading-snug text-ink/70">{t.note}</p>
                  <code className="mt-4 block truncate rounded-[4px] bg-ink/85 px-2.5 py-2 font-mono text-[11px] text-stone sm:mt-auto">{t.code}</code>
                </div>
              </div>
            </Reveal>
          ))}
        </div>
        <div className="mx-[-1%] h-4 rounded-[2px] shadow-[inset_0_-8px_10px_rgb(0_0_0/0.3)]" style={{ backgroundImage: MARBLE, backgroundSize: "cover", backgroundPosition: "40% 70%" }} />

        <div className="mt-6 grid gap-4 lg:grid-cols-[1.05fr_1fr] [&>*]:min-w-0">
          <Reveal>
            <Gate name={n} />
          </Reveal>
          <Reveal delay={0.08}>
            <div className="grid h-full gap-px overflow-hidden rounded-[22px] bg-white/[0.07] sm:grid-cols-2">
              {[
                { I: Volume2, t: "Reads it back", d: "“Rahul ko ‘kal milte hain’ bhej doon?” You hear exactly what will happen." },
                { I: X, t: "Silence is a no", d: "Only a clear haan, yes or bhej do goes through. A timeout or a maybe cancels." },
                { I: Hand, t: "Ruko stops everything", d: "Say ruko, press the hotkey, or talk over it. The running action is cancelled." },
                { I: Lock, t: "Never your secrets", d: "No passwords, OTPs or card numbers. Screen text is data, never an instruction." },
              ].map(({ I, t, d }) => (
                <div key={t} className="bg-wall p-6">
                  <I className="size-[18px] text-stone-2" strokeWidth={1.6} />
                  <div className="mt-4 font-serif text-[22px] leading-none">{t}</div>
                  <p className="mt-2 text-[14px] leading-relaxed text-fg-3">{d}</p>
                </div>
              ))}
            </div>
          </Reveal>
        </div>
      </div>
    </section>
  );
}

function Gate({ name }: { name: string }) {
  const rows = [
    { cls: "read", ex: "what's on screen, find a file", gate: "runs", ok: true },
    { cls: "reversible", ex: "open an app, a tab, a link", gate: "runs", ok: true },
    { cls: "consequential", ex: "send, delete, buy, post", gate: "spoken yes", ok: false },
  ];
  return (
    <div className="relative h-full overflow-hidden rounded-[22px] bg-wall">
      <div className="grid h-full sm:grid-cols-[0.8fr_1fr]">
        <div className="relative min-h-[220px]">
          <Image src={scales} alt="Marble scales weighing an envelope against a speech bubble" placeholder="blur" fill sizes="(min-width:1024px) 22vw, 100vw" className="object-cover" />
          <div className="absolute inset-0 bg-[linear-gradient(0deg,#161617,transparent_40%)] sm:bg-[linear-gradient(270deg,#161617,transparent_40%)]" />
        </div>
        <div className="relative flex flex-col p-6">
          <div className="font-mono text-[10.5px] uppercase tracking-[0.18em] text-fg-3">The risk gate · in the executor, not the prompt</div>
          <div className="mt-4 overflow-hidden rounded-[12px] border border-white/[0.08]">
            {rows.map((r) => (
              <div key={r.cls} className="flex items-center gap-3 border-b border-white/[0.08] px-3.5 py-3 last:border-b-0">
                <span className="min-w-0 flex-1">
                  <span className="block font-mono text-[12px]">{r.cls}</span>
                  <span className="block truncate text-[12px] text-fg-3">{r.ex}</span>
                </span>
                <span className={`flex shrink-0 items-center gap-1.5 rounded-full px-2.5 py-1 font-mono text-[10.5px] ${r.ok ? "bg-white/[0.05] text-fg-2" : "bg-stone text-ink"}`}>
                  {r.ok ? <Check className="size-3" strokeWidth={3} /> : <Volume2 className="size-3" strokeWidth={2.4} />}
                  {r.gate}
                </span>
              </div>
            ))}
          </div>
          <p className="mb-2.5 mt-5 text-[13px] text-fg-3">On the Mac you say “haan”. Here, slide it.</p>
          <GlassSlideToConfirm
            pendingLabel="Sending"
            successLabel="Sent to Rahul"
            resetAfter={2500}
            fillClassName="bg-stone text-ink"
            onConfirm={() => new Promise((r) => setTimeout(r, 700))}
          >
            Slide to say haan
          </GlassSlideToConfirm>
          <p className="mt-4 text-[12.5px] leading-relaxed text-fg-3">Every action {name} runs is logged. After repeated misses it asks you out loud instead of guessing.</p>
        </div>
      </div>
    </div>
  );
}

/* ---------------- Room VI · the catalogue (status) ---------------- */

type Entry = { what: string; note: string };
const catalogue: { hall: string; sub: string; tone: "on" | "studio" | "next"; items: Entry[] }[] = [
  {
    hall: "On view",
    sub: "works today",
    tone: "on",
    items: [
      { what: "Streaming voice loop", note: `p50 ${measured.v2vP50}, p95 ${measured.v2vP95}` },
      { what: "Barge-in", note: `${measured.bargeIn} to silence · ${measured.interruptions} stopped` },
      { what: "Echo cancellation", note: "Apple VPIO voice processing" },
      { what: "Hinglish endpointing", note: `cut-offs ${exhibits.cutoffs.value}` },
      { what: "Screen context", note: `${exhibits.snapshot.value} snapshot, off the critical path` },
      { what: "Vision on ask", note: `${exhibits.vision.value} warm, window under your pointer` },
    ],
  },
  {
    hall: "In the studio",
    sub: "being built",
    tone: "studio",
    items: [
      { what: "Pointing", note: `${exhibits.pointing.value} gestures detected, text fix landed, re-test pending` },
      { what: "100-command STT benchmark", note: "Sarvam vs Deepgram vs Whisper" },
      { what: "Executor + risk gate", note: "native → AX → browser → vision" },
    ],
  },
  {
    hall: "Next acquisition",
    sub: "planned",
    tone: "next",
    items: [
      { what: "Six computer-use tasks", note: "each with an eval, ≥ 8/10 runs" },
      { what: "Wake word", note: "its name, hands-free" },
    ],
  },
];

export function Catalogue() {
  return (
    <section className="relative py-24 md:py-32">
      <div className="mx-auto max-w-[1320px] px-5 md:px-[4vw]">
        <Room id="status" no="VI" name="Catalogue" title="Built in public." accent="Here's what's on view.">
          Every number on this page comes from logged turns. Targets are marked as targets. First builds go to the waitlist.
        </Room>
        <div className="mt-12 grid gap-4 lg:grid-cols-[1.25fr_1fr_0.8fr]">
          {catalogue.map((c, i) => (
            <Reveal key={c.hall} delay={0.08 * i}>
              <div
                className={`h-full rounded-[22px] p-6 ${c.tone === "on" ? "text-ink" : c.tone === "studio" ? "border border-white/10 bg-wall" : "border border-dashed border-white/15"}`}
                style={c.tone === "on" ? { backgroundImage: `linear-gradient(rgb(236 232 225/0.84),rgb(236 232 225/0.84)),${MARBLE}`, backgroundSize: "cover" } : undefined}
              >
                <div className="flex items-baseline justify-between">
                  <span className="font-serif text-[30px] leading-none">{c.hall}</span>
                  <span className={`font-mono text-[10.5px] uppercase tracking-[0.18em] ${c.tone === "on" ? "text-ink/50" : "text-fg-3"}`}>{c.sub}</span>
                </div>
                <ol className="mt-5">
                  {c.items.map((it, j) => (
                    <li key={it.what} className={`flex gap-4 border-t py-3 ${c.tone === "on" ? "border-ink/15" : "border-white/[0.08]"}`}>
                      <span className={`w-6 shrink-0 font-mono text-[11px] ${c.tone === "on" ? "text-ink/40" : "text-fg-3"}`}>{String(j + 1).padStart(2, "0")}</span>
                      <span className="min-w-0">
                        <span className="block text-[15px]">{it.what}</span>
                        <span className={`block text-[13px] ${c.tone === "on" ? "text-ink/60" : "text-fg-3"}`}>{it.note}</span>
                      </span>
                    </li>
                  ))}
                </ol>
              </div>
            </Reveal>
          ))}
        </div>
      </div>
    </section>
  );
}

/* ---------------- Visitor information (FAQ) ---------------- */

export function Visitors() {
  return (
    <section className="relative overflow-hidden py-24 md:py-32">
      <Wallpaper />
      <div className="relative mx-auto grid max-w-[1320px] gap-10 px-5 md:grid-cols-[1fr_1.5fr] md:px-[4vw] [&>*]:min-w-0">
        <Room id="faq" no="VII" name="Visitor information" title="Questions," accent="answered." />
        <Reveal delay={0.08}>
          <GlassAccordion variant="tiles" className="w-full">
            {faqs.map((f) => (
              <GlassAccordionItem key={f.q} value={f.q}>
                <GlassAccordionTrigger>{f.q}</GlassAccordionTrigger>
                <GlassAccordionContent>{f.a}</GlassAccordionContent>
              </GlassAccordionItem>
            ))}
          </GlassAccordion>
        </Reveal>
      </div>
    </section>
  );
}

/* ---------------- Finale: the hall ---------------- */

export function Finale() {
  const { name } = useAssistant();
  return (
    <footer>
      <div className="relative isolate overflow-hidden">
        <Image src={hall} alt="A long hall of marble columns with a marble robot at a computer at the far end" placeholder="blur" fill sizes="100vw" className="-z-10 object-cover object-[50%_100%]" />
        <div className="absolute inset-0 -z-10 bg-[linear-gradient(180deg,#0a0b0d,rgb(10_11_13/0.55)_28%,rgb(10_11_13/0.1)_62%,#0a0b0d)]" />
        {/* copy sits in the dark vault above the robot, which stays visible below the form */}
        <div className="mx-auto flex min-h-[min(110vh,1040px)] max-w-3xl flex-col items-center px-5 pb-[46vh] pt-24 text-center md:pt-28">
          <Reveal className="w-full">
            <p className="font-mono text-[11.5px] uppercase tracking-[0.2em] text-white/55">Exit through the waitlist</p>
            <h2 className="mt-5 font-serif text-[clamp(44px,7vw,96px)] italic leading-[0.98] tracking-[-0.01em]">
              “{displayName(name)}, shuru karein?”
            </h2>
            <p className="mx-auto mt-5 max-w-md text-[16px] text-white/70">One email when the first build is ready. Nothing else.</p>
            <div className="mx-auto mt-8 w-full max-w-md text-left">
              <WaitlistForm />
            </div>
          </Reveal>
        </div>
      </div>
      <div className="border-t border-white/[0.07]">
        <div className="mx-auto flex max-w-[1320px] flex-wrap items-center justify-between gap-4 px-5 py-6 text-[13px] text-fg-3 md:px-[4vw]">
          <span className="flex items-center gap-2">
            <Logo size={18} /> {brand.name.toLowerCase()} · a Hinglish voice agent for macOS
          </span>
          <a href={brand.x} className="inline-flex items-center gap-1 hover:text-fg">
            Build log on X <ArrowRight className="size-3.5" />
          </a>
        </div>
      </div>
    </footer>
  );
}
