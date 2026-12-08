"use client";

import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { motion, useReducedMotion } from "motion/react";
import { Calendar, Folder, Globe, Mail, MessageSquare, StickyNote, SquareTerminal } from "lucide-react";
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
  [7950, 628, 428],
  [11000, 860, 300],
  [12100, 610, 381],
  [19500, 900, 470],
];
const clicks = [5300, 6300, 10200];

// Chat geometry (stage px) so waypoints line up with what's drawn.
const CHAT = { x: 60, y: 64, w: 620, h: 400 };
const TERM = { x: 470, y: 236, w: 560, h: 280 };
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
          <MenuBar wake={wake} hex={hex} active={mode !== "idle"} />
          <NotesWindow />
          <ChatWindow t={t} front={scene === 0} />
          <TerminalWindow t={t} front={scene === 1} hex={hex} />
          <Dock />
          {clicks.map((c) => (t >= c && t < c + 600 ? <Ripple key={c} at={waypointAt(c)} hex={hex} /> : null))}
          <AgentCursor x={cx} y={cy} hex={hex} name={wake} />
        </div>

        {/* The island floats over the desktop in real pixels, so its text stays readable at any stage scale. */}
        <div
          className="absolute inset-x-0 z-40 hidden justify-center transition-opacity duration-500 md:flex"
          style={{ bottom: 76 * scale, opacity: fading ? 0 : 1 }}
          aria-hidden
        >
          <Island t={t} scene={scene} mode={mode} label={modeLabel} wake={wake} hex={hex} />
        </div>
      </div>
      {/* On phones the desktop is too small to cover, so the island sits under it. */}
      <div className="mt-3 flex justify-center md:hidden" aria-hidden>
        <Island t={t} scene={scene} mode={mode} label={modeLabel} wake={wake} hex={hex} />
      </div>
    </div>
  );
}

function waypointAt(time: number) {
  const [, x, y] = latest(waypoints, time);
  return { x, y };
}

// ---------- desktop pieces ----------

function Wallpaper() {
  return (
    <div
      className="absolute inset-0"
      style={{
        background:
          "radial-gradient(60% 70% at 20% 20%, #f6efe4 0%, transparent 60%), radial-gradient(50% 60% at 85% 80%, #e3dccf 0%, transparent 60%), linear-gradient(160deg, #efe8dc, #e2dacc)",
      }}
    />
  );
}

function MenuBar({ wake, hex, active }: { wake: string; hex: string; active: boolean }) {
  return (
    <div className="absolute inset-x-0 top-0 flex h-[26px] items-center justify-between bg-white/45 px-4 text-[12px] text-[#2b2b2b] backdrop-blur">
      <div className="flex items-center gap-4">
        <span className="font-semibold"></span>
        <span className="font-semibold">Chat</span>
        <span>File</span>
        <span>Edit</span>
        <span>View</span>
      </div>
      <div className="flex items-center gap-3">
        <span className="flex items-center gap-1.5 rounded-full bg-black/5 px-2 py-[1px]">
          <span className="size-[7px] rounded-full" style={{ background: active ? hex : "#9b9b9b", boxShadow: active ? `0 0 0 2px ${hex}40` : undefined }} />
          <span className="max-w-[120px] truncate font-medium">{wake}</span>
        </span>
        <span>Sat 9:41</span>
      </div>
    </div>
  );
}

function WindowChrome({ title, dark = false }: { title: string; dark?: boolean }) {
  return (
    <div className={`flex h-[34px] shrink-0 items-center gap-2 border-b px-3 ${dark ? "border-white/5" : "border-black/[0.06]"}`}>
      <span className="size-[11px] rounded-full bg-[#ff5f57]" />
      <span className="size-[11px] rounded-full bg-[#febc2e]" />
      <span className="size-[11px] rounded-full bg-[#28c840]" />
      <span className={`ml-2 text-[12px] font-medium ${dark ? "text-white/50" : "text-black/50"}`}>{title}</span>
    </div>
  );
}

function NotesWindow() {
  return (
    <div className="absolute flex flex-col overflow-hidden rounded-[10px] bg-[#fbfaf7] shadow-[0_18px_50px_-18px_rgb(0_0_0/0.35)] ring-1 ring-black/5" style={{ left: 760, top: 60, width: 290, height: 150 }}>
      <WindowChrome title="Notes" />
      <div className="px-4 py-3 text-[12px] text-[#3a3a3a]">
        <div className="mb-2 text-[14px] font-semibold">Saturday</div>
        {["Rahul se milna", "Fix the dev server", "Mummy ko call"].map((x, i) => (
          <div key={x} className="flex items-center gap-2 py-[2px]">
            <span className={`size-[11px] rounded-full border ${i === 0 ? "border-[#2f80ed] bg-[#2f80ed]" : "border-black/25"}`} />
            <span className={i === 0 ? "text-black/40 line-through" : ""}>{x}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

function ChatWindow({ t, front }: { t: number; front: boolean }) {
  const inDm = t >= 5300;
  const composerFocused = t >= 6300 && t < 10200;
  const typedChars = t < 6400 ? 0 : Math.min(MESSAGE.length, Math.floor((t - 6400) / 55));
  const sent = t >= 10200;
  const composer = sent ? "" : MESSAGE.slice(0, typedChars);
  const hoverSend = t >= 8600 && t < 10200;

  const row = (label: string, active: boolean, top: number) => (
    <div
      className={`absolute inset-x-2 flex h-[26px] items-center rounded-md px-2 text-[13px] ${active ? "bg-[#2f6fed] text-white" : "text-[#3a3a3a]"}`}
      style={{ top }}
    >
      {label}
    </div>
  );

  return (
    <div
      className="absolute flex flex-col overflow-hidden rounded-[10px] bg-white shadow-[0_24px_60px_-20px_rgb(0_0_0/0.4)] ring-1 ring-black/5"
      style={{ left: CHAT.x, top: CHAT.y, width: CHAT.w, height: CHAT.h, zIndex: front ? 3 : 2 }}
    >
      <WindowChrome title="Chat" />
      <div className="flex min-h-0 flex-1">
        <div className="relative w-[170px] shrink-0 border-r border-black/[0.06] bg-[#f6f6f4]">
          <div className="absolute left-4 top-[14px] text-[11px] font-semibold uppercase tracking-wide text-black/35">Channels</div>
          {row("# general", !inDm, 34)}
          {row("# launch", false, 60)}
          <div className="absolute left-4 top-[98px] text-[11px] font-semibold uppercase tracking-wide text-black/35">Direct</div>
          {row("Rahul", inDm, 120)}
          {row("Ananya", false, 146)}
          {row("Kabir", false, 172)}
        </div>
        <div className="relative flex min-w-0 flex-1 flex-col">
          <div className="flex h-[44px] shrink-0 items-center border-b border-black/[0.06] px-4 text-[14px] font-semibold text-[#1f1f1f]">
            {inDm ? "Rahul" : "# general"}
          </div>
          <div className="flex-1 space-y-3 px-4 py-3 text-[13px] text-[#2b2b2b]">
            {inDm ? (
              <>
                <Msg who="Rahul" color="#e8833a" text="Kal mil sakte hain? Kitne baje free hai?" time="Fri 8:12 PM" />
                {sent && <Msg who="You" color="#2f6fed" text={MESSAGE} time="9:41 AM" fresh />}
              </>
            ) : (
              <>
                <Msg who="Ananya" color="#7c5cff" text="Deploy is live on staging." time="9:02 AM" />
                <Msg who="Kabir" color="#18a058" text="Nice, checking it now." time="9:05 AM" />
              </>
            )}
          </div>
          <div className="absolute inset-x-[14px] bottom-[14px] flex h-[44px] items-center gap-2 rounded-lg border px-3 text-[13px]" style={{ borderColor: composerFocused ? "#2f6fed" : "rgb(0 0 0 / 0.12)" }}>
            <span className="min-w-0 flex-1 truncate text-[#1f1f1f]">
              {composer || <span className="text-black/35">{inDm ? "Message Rahul" : "Message #general"}</span>}
              {composerFocused && <span className="ml-[1px] inline-block h-[14px] w-[1.5px] translate-y-[2px] animate-blink bg-[#1f1f1f]" />}
            </span>
            <span className={`rounded-md px-3 py-1 text-[12px] font-semibold text-white transition ${hoverSend ? "bg-[#1f5ad6]" : "bg-[#2f6fed]"} ${composer ? "opacity-100" : "opacity-40"}`}>
              Send
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}

function Msg({ who, color, text, time, fresh }: { who: string; color: string; text: string; time: string; fresh?: boolean }) {
  return (
    <motion.div className="flex gap-2.5" initial={fresh ? { opacity: 0, y: 6 } : false} animate={{ opacity: 1, y: 0 }}>
      <span className="grid size-[28px] shrink-0 place-items-center rounded-md text-[12px] font-bold text-white" style={{ background: color }}>
        {who[0]}
      </span>
      <div>
        <div className="text-[12px]">
          <span className="font-semibold text-[#1f1f1f]">{who}</span> <span className="text-black/40">{time}</span>
        </div>
        <div>{text}</div>
      </div>
    </motion.div>
  );
}

function TerminalWindow({ t, front, hex }: { t: number; front: boolean; hex: string }) {
  const selected = t >= 13600 && t < 19800;
  const lines: [string, string?][] = [
    ["~/code/shop $ npm run dev", "#d6d6d6"],
    ["> shop@0.1.0 dev", "#8a8a8a"],
    ["> next dev", "#8a8a8a"],
    [""],
    ["⨯ Error: listen EADDRINUSE: address already in use :::3000", "#ff6b6b"],
    ["    at Server.setupListenHandle [as _listen2] (node:net:1908:16)", "#8a8a8a"],
    ["    at listenInCluster (node:net:1965:12)", "#8a8a8a"],
    ["~/code/shop $ ", "#d6d6d6"],
  ];
  return (
    <div
      className="absolute flex flex-col overflow-hidden rounded-[10px] bg-[#18191c] shadow-[0_24px_60px_-20px_rgb(0_0_0/0.55)] ring-1 ring-black/40 transition-[transform] duration-500"
      style={{ left: TERM.x, top: TERM.y, width: TERM.w, height: TERM.h, zIndex: front ? 4 : 1, transform: front ? "translateY(0)" : "translateY(6px)" }}
    >
      <WindowChrome title="Terminal — shop" dark />
      <div className="px-[14px] pt-[14px] font-mono text-[12.5px] leading-[20px]">
        {lines.map(([s, c], i) => (
          <div key={i} className="relative whitespace-pre" style={{ color: c }}>
            {i === 4 && (
              <span
                className="absolute -inset-x-1 inset-y-0 rounded-sm transition-opacity duration-300"
                style={{ background: `${hex}33`, outline: `1px solid ${hex}88`, opacity: selected ? 1 : 0 }}
              />
            )}
            <span className="relative">{s || " "}</span>
            {i === lines.length - 1 && <span className="inline-block h-[14px] w-[7px] translate-y-[2px] animate-blink bg-[#d6d6d6]" />}
          </div>
        ))}
      </div>
    </div>
  );
}

function Dock() {
  const icons = [MessageSquare, SquareTerminal, StickyNote, Globe, Mail, Calendar, Folder];
  return (
    <div className="absolute bottom-[12px] left-1/2 z-10 flex -translate-x-1/2 gap-2 rounded-[16px] bg-white/45 p-[6px] ring-1 ring-white/60 backdrop-blur-md">
      {icons.map((I, i) => (
        <span key={i} className="grid size-[40px] place-items-center rounded-[10px] bg-white/80 text-[#3a3a3a] shadow-sm">
          <I size={19} strokeWidth={1.6} />
        </span>
      ))}
    </div>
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
