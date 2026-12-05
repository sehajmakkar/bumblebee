"use client";

/*
  "Works in your apps" section. Based on integration-02 from pinstack.app
  (two floating tile mosaics around centred copy, tiles that hop between cells,
  pointer parallax), re-themed for the dark page and rewritten for Broski:
  there are no integrations, so each tile's tag says HOW it drives that app.

  To add an app: add a row to APPS (and, for phones, to BAND).
*/

import * as React from "react";
import { motion, useInView, useReducedMotion } from "motion/react";
import { ArrowRight, CalendarDays, Folder, ListChecks, Mail, Music, SquareTerminal, StickyNote } from "lucide-react";
import { displayName, useAssistant } from "../assistant-provider";
import {
  AirtableLogo,
  AnalyticsLogo,
  DiscordLogo,
  DropboxLogo,
  FigmaLogo,
  GithubLogo,
  GoogleLogo,
  LinearLogo,
  NotionLogo,
  SlackLogo,
  ZoomLogo,
} from "./brand-logos";

const cn = (...c: (string | false | null | undefined)[]) => c.filter(Boolean).join(" ");

function tint(hex: string, alpha: number) {
  const n = parseInt(hex.slice(1), 16);
  return `rgba(${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}, ${alpha})`;
}

// ---------------------------------------------------------------------------
// How Broski reaches an app (the computer-use tiers, cheapest first)
// ---------------------------------------------------------------------------

const TIERS = {
  native: { label: "AppleScript", dot: "#c6f36d" },
  ax: { label: "Accessibility", dot: "#6cb8ff" },
  web: { label: "Chrome · CDP", dot: "#b197fc" },
} as const;
type Tier = keyof typeof TIERS;

type Side = "left" | "right";
interface App {
  id: string;
  name: string;
  tier: Tier;
  /** glass = frosted dark tile with a full-colour logo; solid = brand-colour tile */
  variant: "glass" | "solid";
  color: string;
  logo: React.ReactNode;
  side: Side;
  /** column counted outward from the copy (0 = nearest); outer ones appear on wider screens */
  col: number;
  row: number;
  /** parallax depth in px at full pointer travel */
  depth: number;
}

const I = "size-[26px] text-white";
const L = "size-[30px]";

export const APPS: App[] = [
  // Left mosaic
  { id: "github", name: "GitHub", tier: "web", variant: "solid", color: "#24292F", logo: <GithubLogo className="size-[30px] text-white" />, side: "left", col: 1, row: 0, depth: 14 },
  { id: "slack", name: "Slack", tier: "ax", variant: "glass", color: "#E01E5A", logo: <SlackLogo className={L} />, side: "left", col: 2, row: 3, depth: 10 },
  { id: "linear", name: "Linear", tier: "ax", variant: "solid", color: "#5E6AD2", logo: <LinearLogo className="size-[28px] text-white" />, side: "left", col: 0, row: 6, depth: 18 },
  { id: "notes", name: "Notes", tier: "native", variant: "solid", color: "#D9A520", logo: <StickyNote className={I} strokeWidth={1.8} />, side: "left", col: 1, row: 9, depth: 12 },
  { id: "figma", name: "Figma", tier: "ax", variant: "glass", color: "#A259FF", logo: <FigmaLogo className="h-[30px] w-[20px]" />, side: "left", col: 4, row: 1, depth: 8 },
  { id: "terminal", name: "Terminal", tier: "native", variant: "solid", color: "#2A2C31", logo: <SquareTerminal className={I} strokeWidth={1.8} />, side: "left", col: 3, row: 5, depth: 11 },
  { id: "zoom", name: "Zoom", tier: "ax", variant: "glass", color: "#2196F3", logo: <ZoomLogo className={L} />, side: "left", col: 4, row: 8, depth: 9 },
  { id: "notion", name: "Notion", tier: "ax", variant: "glass", color: "#9AA0A6", logo: <NotionLogo className="size-[28px] text-white" />, side: "left", col: 5, row: 3, depth: 6 },
  { id: "dropbox", name: "Dropbox", tier: "ax", variant: "solid", color: "#0061FE", logo: <DropboxLogo className="size-[26px] text-white" />, side: "left", col: 6, row: 7, depth: 5 },
  // Right mosaic
  { id: "google", name: "Google Workspace", tier: "web", variant: "glass", color: "#4285F4", logo: <GoogleLogo className={L} />, side: "right", col: 1, row: 1, depth: 14 },
  { id: "airtable", name: "Airtable", tier: "web", variant: "glass", color: "#FCB400", logo: <AirtableLogo className="h-[26px] w-[31px]" />, side: "right", col: 0, row: 4, depth: 18 },
  { id: "calendar", name: "Calendar", tier: "native", variant: "solid", color: "#E5484D", logo: <CalendarDays className={I} strokeWidth={1.8} />, side: "right", col: 2, row: 7, depth: 11 },
  { id: "mail", name: "Mail", tier: "native", variant: "solid", color: "#2F7BF5", logo: <Mail className={I} strokeWidth={1.8} />, side: "right", col: 1, row: 10, depth: 13 },
  { id: "discord", name: "Discord", tier: "ax", variant: "solid", color: "#5865F2", logo: <DiscordLogo className="h-[23px] w-[30px] text-white" />, side: "right", col: 4, row: 0, depth: 8 },
  { id: "reminders", name: "Reminders", tier: "native", variant: "solid", color: "#F28C28", logo: <ListChecks className={I} strokeWidth={1.8} />, side: "right", col: 3, row: 3, depth: 10 },
  { id: "analytics", name: "Google Analytics", tier: "web", variant: "glass", color: "#F9AB00", logo: <AnalyticsLogo className={L} />, side: "right", col: 4, row: 6, depth: 9 },
  { id: "music", name: "Music", tier: "native", variant: "solid", color: "#FA2D48", logo: <Music className={I} strokeWidth={1.8} />, side: "right", col: 6, row: 2, depth: 6 },
  { id: "finder", name: "Finder", tier: "native", variant: "solid", color: "#3B9BFF", logo: <Folder className={I} strokeWidth={1.8} />, side: "right", col: 5, row: 8, depth: 5 },
];

// Phones: a top and a bottom band; col counts from the centre (-3…3), row 0–2.
const BAND: { id: string; band: "top" | "bottom"; col: number; row: number }[] = [
  { id: "github", band: "top", col: -3, row: 1 },
  { id: "figma", band: "top", col: -1, row: 0 },
  { id: "slack", band: "top", col: 1, row: 2 },
  { id: "notes", band: "top", col: 3, row: 0 },
  { id: "google", band: "bottom", col: -3, row: 2 },
  { id: "discord", band: "bottom", col: -1, row: 0 },
  { id: "terminal", band: "bottom", col: 1, row: 1 },
  { id: "calendar", band: "bottom", col: 3, row: 2 },
];

const BY_ID = Object.fromEntries(APPS.map((t) => [t.id, t])) as Record<string, App>;

// Mosaic geometry (px)
const PITCH = 60;
const CELL = 56;
const TILE = 62;
const COLS = 7;
const ROWS = 11;
const COPY_GAP = 300;
const BAND_PITCH = 48;
const BAND_CELL = 44;
const BAND_TILE = 50;
const HOP_EVERY_MS = 2600;
const EASE_OUT = [0.16, 1, 0.3, 1] as const;

/** Deterministic 0–1 noise so the mosaic is identical on server and client */
function noise(a: number, b: number, seed: number) {
  const x = Math.sin(a * 127.1 + b * 311.7 + seed * 74.7) * 43758.5453;
  return x - Math.floor(x);
}

function mosaicCells(cols: number, rows: number, seed: number, colFrom = 0) {
  const cells: { c: number; r: number; o: number; twinkle: number | null }[] = [];
  for (let r = 0; r < rows; r++) {
    for (let c = colFrom; c < colFrom + cols; c++) {
      if (noise(c, r, seed) < 0.42) continue;
      // Rounded so server and client render identical style strings
      const o = Math.round((0.35 + noise(r, c, seed + 1) * 0.65) * 100) / 100;
      const t = noise(c + 9, r + 3, seed + 2);
      cells.push({ c, r, o, twinkle: t > 0.8 ? Math.round(t * 600) / 100 : null });
    }
  }
  return cells;
}

const SIDE_CELLS = { left: mosaicCells(COLS, ROWS, 1), right: mosaicCells(COLS, ROWS, 2) };
const BAND_CELLS = { top: mosaicCells(9, 3, 3, -4), bottom: mosaicCells(9, 3, 4, -4) };

function visibilityClass(col: number) {
  if (col <= 2) return "flex";
  if (col <= 4) return "hidden xl:flex";
  return "hidden 2xl:flex";
}

// ---------------------------------------------------------------------------
// One tile
// ---------------------------------------------------------------------------

function TileFace({ app, size, bobDelay, pinging, reduce }: { app: App; size: number; bobDelay: number; pinging: boolean; reduce: boolean }) {
  const solid = app.variant === "solid";
  const tier = TIERS[app.tier];
  return (
    <div
      className={cn("group/tile relative", !reduce && "animate-tile-bob")}
      style={{ animationDelay: `${bobDelay}s`, animationDuration: `${5.5 + (bobDelay % 2.5)}s` }}
    >
      <span
        aria-hidden
        className="pointer-events-none absolute inset-x-1 -bottom-2 top-3 rounded-[20px] opacity-40 blur-xl transition-opacity duration-300 group-hover/tile:opacity-70"
        style={{ background: tint(app.color, solid ? 0.5 : 0.3) }}
      />
      <span
        aria-hidden
        className={cn("pointer-events-none absolute inset-0 rounded-[18px] opacity-0", pinging && "animate-tile-ping")}
        style={{ boxShadow: `0 0 0 2px ${tier.dot}` }}
      />
      <button
        type="button"
        aria-label={`${app.name}, through ${tier.label}`}
        className={cn(
          "relative flex items-center justify-center overflow-hidden rounded-[18px] outline-none transition-transform duration-300 ease-[cubic-bezier(0.16,1,0.3,1)] group-hover/tile:-translate-y-1 group-hover/tile:scale-[1.06] focus-visible:ring-2 focus-visible:ring-signal/70 focus-visible:ring-offset-2 focus-visible:ring-offset-bg",
          solid
            ? "shadow-[inset_0_1px_0_rgba(255,255,255,0.3),inset_0_0_0_1px_rgba(255,255,255,0.12),0_12px_28px_-12px_rgba(0,0,0,0.8)]"
            : "border border-white/[0.12] bg-white/[0.06] shadow-[inset_0_1px_0_rgba(255,255,255,0.12),0_12px_28px_-12px_rgba(0,0,0,0.8)] backdrop-blur-xl backdrop-saturate-150",
        )}
        style={{
          width: size,
          height: size,
          background: solid ? `linear-gradient(160deg, ${tint(app.color, 0.85)} 0%, ${app.color} 55%)` : undefined,
        }}
      >
        <span
          aria-hidden
          className="pointer-events-none absolute inset-x-0 top-0 h-1/2"
          style={{ background: `linear-gradient(180deg, rgba(255,255,255,${solid ? 0.2 : 0.1}), rgba(255,255,255,0))` }}
        />
        <span className="relative flex items-center justify-center">{app.logo}</span>
      </button>
      {/* Tag: the app and how it's driven */}
      <span className="pointer-events-none absolute left-1/2 top-full z-10 mt-2.5 flex -translate-x-1/2 translate-y-1 items-center gap-1.5 whitespace-nowrap rounded-full border border-white/10 bg-[#16171a]/90 px-2.5 py-1 text-[12px] font-medium text-fg opacity-0 shadow-[0_8px_20px_-8px_rgba(0,0,0,0.8)] backdrop-blur-xl transition-[opacity,transform] duration-200 group-hover/tile:translate-y-0 group-hover/tile:opacity-100 group-focus-within/tile:translate-y-0 group-focus-within/tile:opacity-100">
        <span className="size-1.5 rounded-full" style={{ background: tier.dot }} />
        {app.name}
        <span className="font-mono text-[11px] text-fg-3">{tier.label}</span>
      </span>
    </div>
  );
}

function CountUp({ to, suffix = "", run }: { to: number; suffix?: string; run: boolean }) {
  const ref = React.useRef<HTMLSpanElement>(null);
  React.useEffect(() => {
    const el = ref.current;
    if (!el || !run || to === 0) return;
    let raf = 0;
    const start = performance.now();
    const tick = (now: number) => {
      const p = Math.min(1, (now - start) / 1200);
      el.textContent = Math.round(to * (1 - Math.pow(1 - p, 4))) + suffix;
      if (p < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [to, suffix, run]);
  return (
    <span ref={ref} className="tabular-nums">
      {to + suffix}
    </span>
  );
}

// Facts about the design, not usage numbers: we have no users yet.
const STATS = [
  { to: 0, label: "integrations to set up" },
  { to: 3, label: "ways in before vision" },
  { to: 1, label: "spoken yes before it sends" },
];

// ---------------------------------------------------------------------------
// Section
// ---------------------------------------------------------------------------

export function Apps() {
  const { name } = useAssistant();
  const n = displayName(name);
  const reduce = !!useReducedMotion();
  const sectionRef = React.useRef<HTMLElement>(null);
  const inView = useInView(sectionRef, { once: true, amount: 0.25 });
  const live = useInView(sectionRef, { amount: 0.1 });

  // Desktop tiles glide between free cells of their column
  const [rows, setRows] = React.useState<Record<string, number>>(() => Object.fromEntries(APPS.map((t) => [t.id, t.row])));
  const [ping, setPing] = React.useState<string | null>(null);

  React.useEffect(() => {
    if (reduce || !live) return;
    const id = window.setInterval(() => {
      setRows((prev) => {
        const tile = APPS[Math.floor(Math.random() * APPS.length)];
        const taken = new Set(APPS.filter((t) => t.side === tile.side && t.id !== tile.id).map((t) => `${t.col}:${prev[t.id]}`));
        const near = (r: number) => [-1, 0, 1].some((dc) => [-1, 0, 1].some((dr) => taken.has(`${tile.col + dc}:${r + dr}`)));
        const options = [-2, -1, 1, 2].map((d) => prev[tile.id] + d).filter((r) => r >= 0 && r < ROWS && !near(r));
        if (!options.length) return prev;
        setPing(tile.id);
        return { ...prev, [tile.id]: options[Math.floor(Math.random() * options.length)] };
      });
    }, HOP_EVERY_MS);
    return () => window.clearInterval(id);
  }, [reduce, live]);

  React.useEffect(() => {
    if (!ping) return;
    const t = window.setTimeout(() => setPing(null), 1200);
    return () => window.clearTimeout(t);
  }, [ping]);

  // Pointer parallax, eased, written as CSS vars (no re-render)
  React.useEffect(() => {
    const el = sectionRef.current;
    if (!el || reduce || !window.matchMedia("(pointer: fine)").matches) return;
    const target = { x: 0, y: 0 };
    const cur = { x: 0, y: 0 };
    let raf = 0;
    const onMove = (e: PointerEvent) => {
      const r = el.getBoundingClientRect();
      target.x = ((e.clientX - r.left) / r.width) * 2 - 1;
      target.y = ((e.clientY - r.top) / r.height) * 2 - 1;
    };
    const onLeave = () => {
      target.x = 0;
      target.y = 0;
    };
    const tick = () => {
      cur.x += (target.x - cur.x) * 0.06;
      cur.y += (target.y - cur.y) * 0.06;
      el.style.setProperty("--px", cur.x.toFixed(4));
      el.style.setProperty("--py", cur.y.toFixed(4));
      raf = requestAnimationFrame(tick);
    };
    el.addEventListener("pointermove", onMove);
    el.addEventListener("pointerleave", onLeave);
    raf = requestAnimationFrame(tick);
    return () => {
      el.removeEventListener("pointermove", onMove);
      el.removeEventListener("pointerleave", onLeave);
      cancelAnimationFrame(raf);
    };
  }, [reduce]);

  const enter = (delay: number) =>
    reduce
      ? {}
      : {
          initial: { opacity: 0, y: 18, filter: "blur(8px)" },
          animate: inView ? { opacity: 1, y: 0, filter: "blur(0px)" } : undefined,
          transition: { duration: 0.9, ease: EASE_OUT, delay },
        };

  const tileIn = (order: number) =>
    reduce
      ? {}
      : {
          initial: { opacity: 0, scale: 0.6 },
          animate: inView ? { opacity: 1, scale: 1 } : undefined,
          transition: { type: "spring" as const, stiffness: 260, damping: 22, delay: 0.25 + order * 0.07 },
        };

  const sideMask = (side: Side): React.CSSProperties => {
    const dir = side === "left" ? "to left" : "to right";
    const m = `linear-gradient(${dir}, transparent 0%, #000 22%, #000 78%, transparent 100%), linear-gradient(180deg, transparent 0%, #000 14%, #000 86%, transparent 100%)`;
    return { maskImage: m, WebkitMaskImage: m, maskComposite: "intersect", WebkitMaskComposite: "source-in" };
  };

  const bandMask = (band: "top" | "bottom"): React.CSSProperties => {
    const m = `linear-gradient(90deg, transparent 0%, #000 20%, #000 80%, transparent 100%), linear-gradient(${band === "top" ? "0deg" : "180deg"}, transparent 0%, #000 45%)`;
    return { maskImage: m, WebkitMaskImage: m, maskComposite: "intersect", WebkitMaskComposite: "source-in" };
  };

  const parallax = (depth: number) => ({
    transform: `translate3d(calc(var(--px, 0) * ${depth}px), calc(var(--py, 0) * ${depth}px), 0)`,
  });

  const sideOrder = (t: App) => t.col * 1.4 + Math.abs(t.row - 5) * 0.3;

  const renderBand = (band: "top" | "bottom") => {
    const w = 9 * BAND_PITCH;
    const h = 3 * BAND_PITCH;
    return (
      <div className="relative mx-auto h-[144px] w-full overflow-hidden">
        <div className="absolute left-1/2 top-0 -translate-x-1/2" style={{ width: w, height: h }}>
          <div className="absolute inset-0" style={bandMask(band)}>
            {BAND_CELLS[band].map((cell) => (
              <span
                key={`${cell.c}:${cell.r}`}
                className={cn("absolute rounded-[6px] bg-white/[0.05]", cell.twinkle !== null && !reduce && "animate-tile-twinkle")}
                style={{
                  left: (cell.c + 4) * BAND_PITCH + (BAND_PITCH - BAND_CELL) / 2,
                  top: cell.r * BAND_PITCH + (BAND_PITCH - BAND_CELL) / 2,
                  width: BAND_CELL,
                  height: BAND_CELL,
                  opacity: cell.o,
                  animationDelay: cell.twinkle !== null ? `${cell.twinkle}s` : undefined,
                }}
              />
            ))}
          </div>
          {BAND.filter((b) => b.band === band).map((b, k) => (
            <div
              key={b.id}
              className="absolute"
              style={{ left: (b.col + 4) * BAND_PITCH + (BAND_PITCH - BAND_TILE) / 2, top: b.row * BAND_PITCH + (BAND_PITCH - BAND_TILE) / 2 }}
            >
              <motion.div {...tileIn(k + (band === "bottom" ? 4 : 0))}>
                <TileFace app={BY_ID[b.id]} size={BAND_TILE} bobDelay={k * 0.9 + (band === "bottom" ? 0.4 : 0)} pinging={false} reduce={reduce} />
              </motion.div>
            </div>
          ))}
        </div>
      </div>
    );
  };

  return (
    <section
      ref={sectionRef}
      id="apps"
      className="relative flex w-full scroll-mt-14 flex-col items-center justify-center overflow-hidden border-t border-line lg:min-h-[860px]"
    >
      {/* Soft key light behind the copy, two faint tier-coloured blooms */}
      <div
        aria-hidden
        className="pointer-events-none absolute inset-0"
        style={{
          background:
            "radial-gradient(38% 42% at 50% 48%, rgba(255,255,255,0.045) 0%, rgba(255,255,255,0) 100%), radial-gradient(30% 35% at 22% 30%, rgba(108,184,255,0.06) 0%, rgba(108,184,255,0) 100%), radial-gradient(30% 35% at 80% 72%, rgba(198,243,109,0.05) 0%, rgba(198,243,109,0) 100%)",
        }}
      />

      {/* Desktop side mosaics */}
      {(["left", "right"] as Side[]).map((side) => (
        <div
          key={side}
          className="absolute top-1/2 hidden -translate-y-1/2 lg:block"
          style={{ width: COLS * PITCH, height: ROWS * PITCH, [side === "left" ? "right" : "left"]: `calc(50% + ${COPY_GAP}px)` }}
        >
          <div className="absolute inset-0" style={{ ...sideMask(side), ...parallax(4) }} aria-hidden>
            {SIDE_CELLS[side].map((cell) => {
              const x = side === "left" ? (COLS - 1 - cell.c) * PITCH : cell.c * PITCH;
              return (
                <motion.span
                  key={`${cell.c}:${cell.r}`}
                  initial={reduce ? false : { opacity: 0 }}
                  animate={inView ? { opacity: cell.o } : undefined}
                  transition={{ duration: 0.8, delay: 0.1 + cell.c * 0.06 + cell.r * 0.015 }}
                  className={cn("absolute rounded-[7px] bg-white/[0.045]", cell.twinkle !== null && !reduce && "animate-tile-twinkle")}
                  style={{
                    left: x + (PITCH - CELL) / 2,
                    top: cell.r * PITCH + (PITCH - CELL) / 2,
                    width: CELL,
                    height: CELL,
                    opacity: reduce ? cell.o : undefined,
                    animationDelay: cell.twinkle !== null ? `${cell.twinkle}s` : undefined,
                  }}
                />
              );
            })}
          </div>

          {APPS.filter((t) => t.side === side).map((t) => {
            const x = side === "left" ? (COLS - 1 - t.col) * PITCH : t.col * PITCH;
            return (
              <div
                key={t.id}
                className={cn("absolute transition-[top] duration-[1100ms] ease-[cubic-bezier(0.65,0,0.35,1)] hover:z-20", visibilityClass(t.col))}
                style={{ left: x + (PITCH - TILE) / 2, top: rows[t.id] * PITCH + (PITCH - TILE) / 2 }}
              >
                <div style={parallax(t.depth)}>
                  <motion.div {...tileIn(sideOrder(t))}>
                    <TileFace app={t} size={TILE} bobDelay={(t.col * 1.3 + t.row * 0.7) % 4} pinging={ping === t.id} reduce={reduce} />
                  </motion.div>
                </div>
              </div>
            );
          })}
        </div>
      ))}

      {/* Phones: top band */}
      <div className="relative w-full pt-10 lg:hidden">{renderBand("top")}</div>

      {/* Copy */}
      <div className="relative z-10 mx-auto flex w-full max-w-[560px] flex-col items-center px-5 py-8 text-center sm:px-0 lg:py-24">
        <motion.span
          {...enter(0)}
          className="inline-flex items-center gap-2 rounded-full border border-line-2 bg-white/[0.04] py-1 pl-2 pr-3 font-mono text-[11px] uppercase tracking-[0.14em] text-fg-2 backdrop-blur-xl"
        >
          <span className="relative flex size-1.5">
            <span className="absolute inline-flex size-full rounded-full bg-signal opacity-60 motion-safe:animate-ping" />
            <span className="relative inline-flex size-1.5 rounded-full bg-signal" />
          </span>
          Works in your apps
        </motion.span>

        <motion.h2
          {...enter(0.07)}
          className="mt-5 text-balance bg-gradient-to-b from-fg from-50% to-fg-2 bg-clip-text pb-1 text-[40px] font-medium leading-[1.02] tracking-[-0.045em] text-transparent min-[400px]:text-[46px] sm:text-[56px] lg:text-[60px]"
        >
          No integrations. It uses your apps like you do.
        </motion.h2>

        <motion.p {...enter(0.15)} className="mt-5 max-w-[470px] text-[15px] leading-[1.6] text-fg-2 sm:text-[17px]">
          {n} talks to the apps you already have: AppleScript where the app speaks it, the accessibility tree where it
          doesn&apos;t, and your own Chrome for the web. Nothing to connect per app.
        </motion.p>

        <motion.dl
          {...enter(0.23)}
          className="mt-8 grid w-full max-w-[480px] grid-cols-3 divide-x divide-white/[0.08] rounded-[20px] border border-line-2 bg-white/[0.03] py-4 backdrop-blur-xl"
        >
          {STATS.map((s) => (
            <div key={s.label} className="flex flex-col items-center px-2">
              <dt className="order-2 mt-1.5 text-[11.5px] leading-tight text-fg-3 sm:text-[12.5px]">{s.label}</dt>
              <dd className="order-1 font-mono text-[26px] leading-none tracking-tight text-fg sm:text-[30px]">
                <CountUp to={s.to} run={inView && !reduce} />
              </dd>
            </div>
          ))}
        </motion.dl>

        {/* Legend for the tile tags */}
        <motion.ul {...enter(0.27)} className="mt-5 flex flex-wrap justify-center gap-x-4 gap-y-2 font-mono text-[11px] text-fg-3">
          {(Object.keys(TIERS) as Tier[]).map((k) => (
            <li key={k} className="flex items-center gap-1.5">
              <span className="size-1.5 rounded-full" style={{ background: TIERS[k].dot }} />
              {TIERS[k].label}
            </li>
          ))}
          <li className="hidden text-fg-3/80 lg:block">· hover a tile</li>
        </motion.ul>

        <motion.div {...enter(0.31)} className="mt-7 flex flex-wrap items-center justify-center gap-2.5 sm:gap-3">
          <a
            href="#join"
            className="group relative inline-flex h-11 items-center gap-2 overflow-hidden rounded-full bg-fg px-5 text-[14px] font-medium text-bg transition-transform duration-200 hover:-translate-y-px active:translate-y-0"
          >
            <span aria-hidden className="pointer-events-none absolute inset-y-0 -left-1/2 w-1/3 -skew-x-12 bg-white/40 opacity-0 transition-[left,opacity] duration-700 group-hover:left-[130%] group-hover:opacity-100" />
            Join the waitlist
            <ArrowRight className="size-4 transition-transform duration-200 group-hover:translate-x-0.5" />
          </a>
          <a
            href="#hands"
            className="inline-flex h-11 items-center rounded-full border border-line-2 bg-white/[0.04] px-5 text-[14px] font-medium text-fg backdrop-blur-xl transition-colors hover:bg-white/[0.08]"
          >
            How it picks a path
          </a>
        </motion.div>
      </div>

      {/* Phones: bottom band */}
      <div className="relative w-full pb-10 lg:hidden">{renderBand("bottom")}</div>
    </section>
  );
}
