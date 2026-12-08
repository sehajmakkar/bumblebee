"use client";

import { useEffect, useLayoutEffect, useRef, useState, useSyncExternalStore } from "react";
import { motion, useReducedMotion } from "motion/react";
import { ArrowUp, BatteryFull, Search, SlidersHorizontal, SquarePen, Wifi } from "lucide-react";
import texture from "@/assets/marble/texture.jpg";
import { AppleLogo, Dock, MacWindow, NODE_EADDRINUSE, SYSTEM_FONT, TERM_FONT, TrafficLights } from "./mac";
import { displayName, useAssistant } from "../assistant-provider";

/*
  The hero demo: a light macOS desktop where the visitor's named agent cursor
  carries out two spoken tasks. Everything is driven by one looping clock `t`
  (ms). Each piece of UI reads `t` and decides what it shows, so the script
  below is the single source of truth for the timing.

  The stage is drawn at a fixed 1100×640 and scaled to fit, like a screenshot.
*/

const W = 1100;
const H = 640;
const LOOP = 21000;
const STATIC_T = 10800; // what reduced-motion visitors see: message sent

// ---------- the script ----------

type Word = [text: string, at: number, filler?: boolean];
type Line =
  | { who: "you"; words: Word[] }
  | { who: "bot"; text: string; start: number; cut?: number };

const scriptLines = (wake: string): { scene: 0 | 1; line: Line }[] => [
  {
    scene: 0,
    line: {
      who: "you",
      words: [
        [`${wake},`, 300], ["Rahul", 650], ["ko", 850], ["bol", 1000], ["de…", 1200],
        ["matlab…", 1900, true], ["kal", 2600], ["11", 2800], ["baje", 3000], ["milte", 3200], ["hain.", 3400],
      ],
    },
  },
  { scene: 0, line: { who: "bot", text: "Theek hai, likh raha hoon.", start: 4250 } },
  { scene: 0, line: { who: "bot", text: "Rahul ko “Kal 11 baje milte hain.” bhej doon?", start: 7900 } },
  { scene: 0, line: { who: "you", words: [["haan,", 9400], ["bhej", 9650], ["do.", 9850]] } },
  {
    scene: 1,
    line: { who: "you", words: [[`${wake},`, 12200], ["yeh", 12550], ["error", 12750], ["kya", 13000], ["hai?", 13150]] },
  },
  {
    scene: 1,
    line: {
      who: "bot",
      text: "Port 3000 pe pehle se ek server chal raha hai. Purana wala band karke dobara chalao, uske liye main",
      start: 13900,
      cut: 15605,
    },
  },
  { scene: 1, line: { who: "you", words: [["ruko.", 15600]] } },
  { scene: 1, line: { who: "you", words: [["bas", 16300], ["command", 16500], ["bata", 16750], ["do.", 16950]] } },
  { scene: 1, line: { who: "bot", text: "lsof -i :3000 chalao, phir us PID ko kill kar do.", start: 17700 } },
];

type Trace = { at: number; k: string; v: string; hot?: boolean };
const traceRows: Trace[] = [
  { at: 2300, k: "hold", v: "pause after “matlab…” is a filler, keep listening" },
  { at: 3600, k: "vad", v: "speech end" },
  { at: 3800, k: "+204 ms", v: "end of turn · VAD 200 + Smart Turn 4" },
  { at: 3990, k: "+185 ms", v: "transcript · Sarvam saaras:v4 codemix" },
  { at: 4130, k: "+142 ms", v: "first token · Groq" },
  { at: 4250, k: "+117 ms", v: "first audio · Cartesia", hot: true },
  { at: 5300, k: "ax", v: "click  Chat ▸ Rahul" },
  { at: 6300, k: "ax", v: "type   composer" },
  { at: 7900, k: "gate", v: "chat.send is consequential → needs a spoken yes", hot: true },
  { at: 10200, k: "ok", v: "heard “haan” → sent · logged to actions.jsonl" },
  { at: 13300, k: "vad", v: "speech end" },
  { at: 13500, k: "ctx", v: "Terminal · selection · AX tree" },
  { at: 15600, k: "barge", v: "“ruko” → audio flushed 5 ms after VAD", hot: true },
  { at: 16950, k: "vad", v: "speech end" },
  { at: 17700, k: "ctx", v: "answering from the same screen context" },
];

type Mode = "idle" | "listening" | "thinking" | "speaking" | "acting" | "waiting" | "done" | "stopped";
const modes: [number, Mode, string][] = [
  [0, "listening", "Listening"],
  [3600, "thinking", "Thinking"],
  [4250, "speaking", "Speaking"],
  [5200, "acting", "Working in Chat"],
  [7900, "speaking", "Asking first"],
  [9300, "waiting", "Listening for a yes"],
  [10200, "done", "Sent"],
  [12000, "listening", "Listening"],
  [13300, "thinking", "Reading the screen"],
  [13900, "speaking", "Speaking"],
  [15600, "stopped", "Stopped"],
  [16200, "listening", "Listening"],
  [17000, "thinking", "Thinking"],
  [17700, "speaking", "Speaking"],
  [19500, "idle", "Ready"],
];

// Cursor waypoints in stage px. The cursor eases to the latest one.
const waypoints: [number, number, number][] = [
  [0, 900, 470],
  [4400, 132, 230],
  [5500, 330, 428],
  [7950, 652, 430],
  [11000, 860, 300],
  [12100, 690, 247],
  [19500, 900, 470],
];
const clicks = [5300, 6300, 10200];

// Chat geometry (stage px) so waypoints line up with what's drawn.
const CHAT = { x: 60, y: 64, w: 620, h: 400 };
const TERM = { x: 455, y: 150, w: 600, h: 404 };
const MESSAGE = "Kal 11 baje milte hain.";

// ---------- clock ----------

function useLoopClock(ref: React.RefObject<HTMLElement | null>) {
  const reduce = useReducedMotion();
  const [t, setT] = useState(reduce ? STATIC_T : 0);
  useEffect(() => {
    if (reduce) {
      setT(STATIC_T);
      return;
    }
    let visible = false;
    let elapsed = 0;
    let last = performance.now();
    const io = new IntersectionObserver(([e]) => (visible = e.isIntersecting), { threshold: 0.15 });
    if (ref.current) io.observe(ref.current);
    const id = window.setInterval(() => {
      const now = performance.now();
      if (visible && document.visibilityState === "visible") elapsed += now - last;
      last = now;
      setT(elapsed % LOOP);
    }, 50);
    return () => {
      io.disconnect();
      window.clearInterval(id);
    };
  }, [reduce, ref]);
  return t;
}

// md breakpoint, read without a hydration mismatch (the server assumes wide).
function useWide() {
  return useSyncExternalStore(
    (cb) => {
      const m = window.matchMedia("(min-width: 768px)");
      m.addEventListener("change", cb);
      return () => m.removeEventListener("change", cb);
    },
    () => window.matchMedia("(min-width: 768px)").matches,
    () => true,
  );
}

function useFitScale(ref: React.RefObject<HTMLElement | null>) {
  const [scale, setScale] = useState(1);
  useLayoutEffect(() => {
    const el = ref.current;
    if (!el) return;
    const ro = new ResizeObserver(([e]) => setScale(e.contentRect.width / W));
    ro.observe(el);
    return () => ro.disconnect();
  }, [ref]);
  return scale;
}

function latest<R extends readonly [number, ...unknown[]]>(rows: readonly R[], t: number): R {
  let r = rows[0];
  for (const row of rows) if (row[0] <= t) r = row;
  return r;
}

// ---------- the component ----------

export function Stage() {
  const { name, hex } = useAssistant();
  const wake = displayName(name);
  const outer = useRef<HTMLDivElement>(null);
  const fit = useRef<HTMLDivElement>(null);
  const t = useLoopClock(outer);
  const scale = useFitScale(fit);
  const wide = useWide();

  const scene = t < 11800 ? 0 : 1;
  const [, mode, modeLabel] = latest(modes, t);
  const [, cx, cy] = latest(waypoints, t);
  const fading = t > LOOP - 500 || t < 150;

  return (
    <div ref={outer}>
      {/* Desktop */}
      <div
        ref={fit}
        className="relative w-full overflow-hidden rounded-[14px] border border-line-2 shadow-[0_40px_120px_-30px_rgb(0_0_0/0.9)]"
        style={{ height: H * scale }}
        role="img"
        aria-label={`Demo: ${wake}, a voice agent, messages Rahul after a spoken yes, then explains a Terminal error and stops when interrupted.`}
      >
        <div
          className="absolute left-0 top-0 origin-top-left select-none transition-opacity duration-500"
          style={{ width: W, height: H, transform: `scale(${scale})`, opacity: fading ? 0 : 1 }}
          aria-hidden
        >
          <Wallpaper />
          <MenuBar wake={wake} hex={hex} active={mode !== "idle"} scene={scene} />
          <NotesWindow />
          <ChatWindow t={t} front={scene === 0} />
          <TerminalWindow t={t} front={scene === 1} hex={hex} />
          <div className="absolute inset-x-0 bottom-[6px] z-10 flex justify-center">
            <Dock running={["finder", "messages", "notes", "terminal"]} />
          </div>
          {clicks.map((c) => (t >= c && t < c + 600 ? <Ripple key={c} at={waypointAt(c)} hex={hex} /> : null))}
          <AgentCursor x={cx} y={cy} hex={hex} name={wake} />
        </div>

        {/* The island floats over the desktop in real pixels, so its text stays readable at any stage scale. */}
        {wide && (
          <div className="absolute inset-x-0 z-40 flex justify-center transition-opacity duration-500" style={{ bottom: 76 * scale, opacity: fading ? 0 : 1 }} aria-hidden>
            <Island t={t} scene={scene} mode={mode} label={modeLabel} wake={wake} hex={hex} />
          </div>
        )}
      </div>
      {/* On phones the desktop is too small to cover, so the island sits under it. One island only: a hidden twin breaks layout animation. */}
      {!wide && (
        <div className="mt-3 flex justify-center" aria-hidden>
          <Island t={t} scene={scene} mode={mode} label={modeLabel} wake={wake} hex={hex} />
        </div>
      )}
    </div>
  );
}

function waypointAt(time: number) {
  const [, x, y] = latest(waypoints, time);
  return { x, y };
}

// ---------- desktop pieces: real macOS ----------

function Wallpaper() {
  // White Carrara as the desktop picture, the same stone as the site.
  return <div className="absolute inset-0" style={{ backgroundImage: `url(${texture.src})`, backgroundSize: "cover", backgroundPosition: "40% 50%" }} />;
}

const MENUS: Record<0 | 1, [string, string[]]> = {
  0: ["Messages", ["File", "Edit", "View", "Conversations", "Window", "Help"]],
  1: ["Terminal", ["Shell", "Edit", "View", "Window", "Help"]],
};

function MenuBar({ wake, hex, active, scene }: { wake: string; hex: string; active: boolean; scene: 0 | 1 }) {
  const [app, menus] = MENUS[scene];
  return (
    <div
      className="absolute inset-x-0 top-0 z-20 flex h-[24px] items-center justify-between bg-white/50 px-[14px] text-[13px] text-[#1d1d1f] backdrop-blur-xl"
      style={{ fontFamily: SYSTEM_FONT }}
    >
      <div className="flex items-center gap-[18px]">
        <AppleLogo size={14} />
        <span className="font-bold">{app}</span>
        {menus.map((m) => (
          <span key={m}>{m}</span>
        ))}
      </div>
      <div className="flex items-center gap-[14px]">
        <span className="flex items-center gap-1.5 rounded-[5px] px-1.5 py-[1px]" style={{ background: active ? "rgb(0 0 0 / 0.07)" : undefined }}>
          <span className="size-[7px] rounded-full" style={{ background: active ? hex : "#9b9b9b", boxShadow: active ? `0 0 0 2px ${hex}55` : undefined }} />
          <span className="max-w-[110px] truncate font-medium">{wake}</span>
        </span>
        <BatteryFull size={17} strokeWidth={1.6} />
        <Wifi size={15} strokeWidth={2} />
        <Search size={13} strokeWidth={2.2} />
        <SlidersHorizontal size={14} strokeWidth={2} />
        <span className="tabular-nums">Sat 7 Dec&nbsp;&nbsp;9:41</span>
      </div>
    </div>
  );
}

function NotesWindow() {
  return (
    <MacWindow title="Notes" body="#fffdf7" className="absolute" style={{ left: 760, top: 60, width: 290, height: 150 }}>
      <div className="px-4 py-3 text-[12.5px] text-[#1d1d1f]">
        <div className="mb-1.5 text-[15px] font-bold">Saturday</div>
        {["Rahul se milna", "Fix the dev server", "Mummy ko call"].map((x, i) => (
          <div key={x} className="flex items-center gap-2 py-[2px]">
            <span className={`grid size-[13px] place-items-center rounded-full border ${i === 0 ? "border-[#e5a50a] bg-[#e5a50a]" : "border-black/25"}`}>
              {i === 0 && <span className="text-[8px] font-bold leading-none text-white">✓</span>}
            </span>
            <span className={i === 0 ? "text-black/40" : ""}>{x}</span>
          </div>
        ))}
      </div>
    </MacWindow>
  );
}

const PEOPLE = [
  { n: "Ananya", init: "A", last: "Deploy is live on staging.", time: "9:05" },
  { n: "Rahul", init: "R", last: "Kal mil sakte hain? Kitne baje free hai?", time: "Yesterday" },
  { n: "Kabir", init: "K", last: "Bhai PR dekh liya?", time: "Yesterday" },
  { n: "Mummy", init: "M", last: "Khana kha liya?", time: "Thursday" },
];

// Messages, laid out so the cursor's waypoints land on Rahul's row and the field.
function ChatWindow({ t, front }: { t: number; front: boolean }) {
  const inDm = t >= 5300;
  const focused = t >= 6300 && t < 10200;
  const typed = t < 6400 ? 0 : Math.min(MESSAGE.length, Math.floor((t - 6400) / 55));
  const sent = t >= 10200;
  const draft = sent ? "" : MESSAGE.slice(0, typed);
  const who = inDm ? PEOPLE[1] : PEOPLE[0];
  return (
    <div
      className="absolute flex overflow-hidden rounded-[10px] bg-white shadow-[0_0_0_0.5px_rgb(0_0_0/0.22),0_18px_48px_-8px_rgb(0_0_0/0.32)]"
      style={{ left: CHAT.x, top: CHAT.y, width: CHAT.w, height: CHAT.h, zIndex: front ? 3 : 2, fontFamily: SYSTEM_FONT }}
    >
      {/* sidebar */}
      <div className="relative w-[210px] shrink-0 border-r border-black/[0.08] bg-[#f2f1f6]">
        <div className="absolute left-[9px] top-[9px]">
          <TrafficLights />
        </div>
        <SquarePen size={15} strokeWidth={1.7} className="absolute right-[12px] top-[7px] text-black/50" />
        <div className="absolute inset-x-[10px] top-[42px] flex h-[26px] items-center gap-1.5 rounded-[7px] bg-black/[0.06] px-2 text-[12.5px] text-black/40">
          <Search size={12} strokeWidth={2.2} /> Search
        </div>
        {PEOPLE.map((p, i) => {
          const on = p.n === who.n;
          return (
            <div
              key={p.n}
              className={`absolute inset-x-[8px] flex h-[52px] items-center gap-2.5 rounded-[8px] px-2 ${on ? "bg-[#0a84ff] text-white" : "text-[#1d1d1f]"}`}
              style={{ top: 80 + i * 56 }}
            >
              <span className="grid size-[36px] shrink-0 place-items-center rounded-full bg-[linear-gradient(180deg,#a8adb9,#868b97)] text-[15px] font-medium text-white">{p.init}</span>
              <span className="min-w-0 flex-1">
                <span className="flex items-baseline justify-between gap-1">
                  <span className="text-[13px] font-semibold">{p.n}</span>
                  <span className={`text-[11px] ${on ? "text-white/80" : "text-black/40"}`}>{p.time}</span>
                </span>
                <span className={`block truncate text-[12px] ${on ? "text-white/85" : "text-black/45"}`}>{p.last}</span>
              </span>
            </div>
          );
        })}
      </div>
      {/* conversation */}
      <div className="relative flex min-w-0 flex-1 flex-col">
        <div className="flex h-[52px] shrink-0 items-center justify-center gap-2 border-b border-black/[0.07] text-[13px] text-[#1d1d1f]">
          <span className="text-black/40">To:</span>
          <span className="font-medium">{who.n}</span>
        </div>
        <div className="flex flex-1 flex-col gap-1.5 px-4 pt-4 text-[13px]">
          <div className="mb-1 text-center text-[10.5px] text-black/40">{inDm ? "Yesterday 8:12 PM" : "Today 9:02 AM"}</div>
          {inDm ? (
            <>
              <Bubble text="Kal mil sakte hain? Kitne baje free hai?" />
              {sent && (
                <>
                  <div className="mt-2 text-center text-[10.5px] text-black/40">Today 9:41 AM</div>
                  <Bubble text={MESSAGE} me fresh />
                  <div className="text-right text-[10.5px] text-black/40">Delivered</div>
                </>
              )}
            </>
          ) : (
            <>
              <Bubble text="Deploy is live on staging." />
              <Bubble text="Nice, checking it now." me />
            </>
          )}
        </div>
        {/* field: Return (or the arrow) sends */}
        <div className="absolute inset-x-[14px] bottom-[16px] flex items-center gap-2">
          <span className="grid size-[26px] shrink-0 place-items-center rounded-full bg-black/[0.06] text-[16px] leading-none text-black/50">+</span>
          <div
            className="flex h-[32px] min-w-0 flex-1 items-center rounded-full border px-3 text-[13px]"
            style={{ borderColor: focused ? "rgb(10 132 255 / 0.6)" : "rgb(0 0 0 / 0.14)", boxShadow: focused ? "0 0 0 3px rgb(10 132 255 / 0.18)" : undefined }}
          >
            <span className="min-w-0 flex-1 truncate text-[#1d1d1f]">
              {draft || <span className="text-black/35">iMessage</span>}
              {focused && <span className="ml-[1px] inline-block h-[14px] w-[1.5px] translate-y-[2px] animate-blink bg-[#0a84ff]" />}
            </span>
            {draft && (
              <span className="-mr-2 grid size-[24px] place-items-center rounded-full bg-[#0a84ff] text-white">
                <ArrowUp size={14} strokeWidth={2.6} />
              </span>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

function Bubble({ text, me, fresh }: { text: string; me?: boolean; fresh?: boolean }) {
  return (
    <motion.div
      className={`max-w-[72%] rounded-[17px] px-3 py-[6px] leading-snug ${me ? "self-end bg-[#0a84ff] text-white" : "self-start bg-[#e9e9eb] text-[#1d1d1f]"}`}
      initial={fresh ? { opacity: 0, y: 8, scale: 0.96 } : false}
      animate={{ opacity: 1, y: 0, scale: 1 }}
    >
      {text}
    </motion.div>
  );
}

// Terminal, Pro profile: black glass body under the light title bar of a light-mode Mac.
const TERM_ROWS = 26;
function TerminalWindow({ t, front, hex }: { t: number; front: boolean; hex: string }) {
  const selected = t >= 13600 && t < 19800;
  const lines = NODE_EADDRINUSE.slice(-TERM_ROWS);
  return (
    <MacWindow
      title="shop — -zsh — 80×24"
      body="rgb(0 0 0 / 0.9)"
      className="absolute transition-transform duration-500"
      style={{ left: TERM.x, top: TERM.y, width: TERM.w, height: TERM.h, zIndex: front ? 4 : 1, transform: front ? "translateY(0)" : "translateY(6px)" }}
    >
      <div className="px-[6px] pt-[6px] text-[11px] leading-[14px] text-[#f2f2f2]" style={{ fontFamily: TERM_FONT }}>
        {lines.map((l, i) => (
          <div key={i} className="relative whitespace-pre">
            {l.g === "err" && (
              <span
                className="absolute -inset-x-[2px] inset-y-0 transition-opacity duration-300"
                style={{ background: `${hex}40`, boxShadow: `inset 0 0 0 1px ${hex}aa`, opacity: selected ? 1 : 0 }}
              />
            )}
            <span className="relative">{l.t || " "}</span>
            {i === lines.length - 1 && <span className="relative inline-block h-[13px] w-[7px] translate-y-[2px] bg-[#f2f2f2]/80" />}
          </div>
        ))}
      </div>
    </MacWindow>
  );
}

function Ripple({ at, hex }: { at: { x: number; y: number }; hex: string }) {
  return (
    <span
      className="pointer-events-none absolute z-20 size-[34px] animate-ping-once rounded-full"
      style={{ left: at.x, top: at.y, border: `2px solid ${hex}`, background: `${hex}33` }}
    />
  );
}

function AgentCursor({ x, y, hex, name }: { x: number; y: number; hex: string; name: string }) {
  return (
    <motion.div
      className="pointer-events-none absolute left-0 top-0 z-30"
      initial={false}
      animate={{ x, y }}
      transition={{ duration: 0.85, ease: [0.65, 0, 0.25, 1] }}
    >
      <svg width="22" height="26" viewBox="0 0 22 26" className="-translate-x-[3px] -translate-y-[2px] drop-shadow-[0_2px_3px_rgb(0_0_0/0.35)]">
        <path d="M3 2 L3 21 L8 16.5 L11.5 24 L15 22.5 L11.6 15.2 L18.5 15 Z" fill={hex} stroke="#111" strokeWidth="1.4" strokeLinejoin="round" />
      </svg>
      <span
        className="absolute left-[16px] top-[20px] max-w-[160px] truncate whitespace-nowrap rounded-[6px] px-2 py-[3px] text-[12px] font-semibold text-[#111] shadow-md"
        style={{ background: hex }}
      >
        {name}
      </span>
    </motion.div>
  );
}

// ---------- the island: state, live transcript and trace in one pill ----------

function Island({ t, scene, mode, label, wake, hex }: { t: number; scene: 0 | 1; mode: Mode; label: string; wake: string; hex: string }) {
  const lines = scriptLines(wake).filter((l) => l.scene === scene).map((l) => l.line);
  const current = [...lines].reverse().find((l) => (l.who === "you" ? l.words[0][1] : l.start) <= t);
  const trace = [...traceRows].reverse().find((r) => r.at <= t && (scene === 0 ? r.at < 11800 : r.at >= 11800));
  const active = mode !== "idle";
  const fresh = trace && t - trace.at < 2400;
  return (
    <motion.div
      layout
      transition={{ type: "spring", stiffness: 380, damping: 34 }}
      className={`overflow-hidden rounded-[22px] bg-[#111214]/88 text-white shadow-[0_18px_50px_-12px_rgb(0_0_0/0.7)] ring-1 ring-white/10 backdrop-blur-xl ${active ? "w-[min(560px,calc(100%-24px))]" : "w-[260px]"}`}
    >
      <motion.div layout="position" className="flex h-[38px] items-center gap-2.5 px-4">
        <Bars mode={mode} hex={hex} />
        <span className="whitespace-nowrap text-[12.5px] font-medium">{label}</span>
        {!active && <span className="truncate text-[12.5px] text-white/45">say “{wake}”</span>}
        {active && fresh && trace && (
          <motion.span
            key={trace.at}
            initial={{ opacity: 0, x: 6 }}
            animate={{ opacity: 1, x: 0 }}
            className="ml-auto flex min-w-0 items-center gap-1.5 font-mono text-[11px]"
          >
            <span className="shrink-0" style={{ color: trace.hot ? hex : "rgb(255 255 255 / 0.45)" }}>
              {trace.k}
            </span>
            <span className={`truncate ${trace.hot ? "text-white/85" : "text-white/50"}`}>{trace.v}</span>
          </motion.span>
        )}
      </motion.div>
      {active && current && (
        <motion.div
          layout="position"
          key={`${scene}-${current.who}-${current.who === "you" ? current.words[0][1] : current.start}`}
          initial={{ opacity: 0, y: 4 }}
          animate={{ opacity: 1, y: 0 }}
          className="border-t border-white/[0.07] px-4 pb-3 pt-2.5 text-[14px] leading-snug"
        >
          {current.who === "you" ? (
            <span>
              {current.words
                .filter((w) => w[1] <= t)
                .map(([w, , filler], j) => (
                  <span key={j} className={filler ? "text-white/40" : "text-white"}>
                    {j > 0 && " "}
                    {w}
                  </span>
                ))}
            </span>
          ) : (
            <BotText line={current} t={t} hex={hex} />
          )}
        </motion.div>
      )}
    </motion.div>
  );
}

function Bars({ mode, hex }: { mode: Mode; hex: string }) {
  const userTalking = mode === "listening" || mode === "waiting";
  const botTalking = mode === "speaking";
  const thinking = mode === "thinking" || mode === "acting";
  const bars = [0.45, 0.8, 0.6, 1, 0.7, 0.5, 0.85];
  return (
    <span className="flex h-[14px] items-center gap-[2.5px]">
      {bars.map((b, i) => (
        <span
          key={i}
          className={`block w-[2.5px] rounded-full ${userTalking || botTalking ? "animate-bar" : thinking ? "animate-blink" : ""}`}
          style={{
            height: userTalking || botTalking ? `${b * 100}%` : "3px",
            background: botTalking || thinking ? hex : userTalking ? "#ffffff" : mode === "stopped" ? "#ff6b6b" : mode === "done" ? hex : "#6b6e76",
            animationDelay: `${i * 0.08}s`,
          }}
        />
      ))}
    </span>
  );
}

function BotText({ line, t, hex }: { line: Extract<Line, { who: "bot" }>; t: number; hex: string }) {
  const until = line.cut && t >= line.cut ? line.cut : t;
  const chars = Math.max(0, Math.floor((until - line.start) / 32));
  const cut = line.cut !== undefined && t >= line.cut;
  return (
    <span style={{ color: hex }}>
      {line.text.slice(0, chars)}
      {cut && <span className="text-white/40">— </span>}
      {cut && (
        <span className="ml-1 rounded border border-[#ff6b6b]/40 px-1.5 py-[1px] font-mono text-[10.5px] uppercase tracking-wider text-[#ff8a8a]">
          stopped
        </span>
      )}
    </span>
  );
}
