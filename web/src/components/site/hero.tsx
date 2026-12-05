"use client";

import { GlassBadge } from "@/components/liquid-glass/glass-badge";
import { GlassButton } from "@/components/liquid-glass/glass-button";
import { GlassTabs } from "@/components/liquid-glass/glass-tabs";
import { brand, cursorColors, measured, type CursorColor } from "@/config/site";
import { displayName, useAssistant } from "../assistant-provider";
import { Stage } from "./stage";
import { Wallpaper } from "./wallpaper";
import { WaitlistForm } from "./waitlist-form";

export function Logo({ size = 22 }: { size?: number }) {
  const { hex } = useAssistant();
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden>
      <rect x="0.5" y="0.5" width="23" height="23" rx="6" fill="#16171a" stroke="rgb(255 255 255 / 0.14)" />
      <path d="M7 5.5 L7 17.5 L10.2 14.6 L12.4 19.2 L14.5 18.3 L12.4 13.8 L16.6 13.6 Z" fill={hex} />
    </svg>
  );
}

export function Nav() {
  return (
    <header className="sticky top-0 z-40 border-b border-line bg-bg/75 backdrop-blur-md">
      <nav className="mx-auto flex h-14 max-w-6xl items-center justify-between px-5">
        <a href="#top" className="flex items-center gap-2" aria-label={`${brand.name} home`}>
          <Logo />
          <span className="text-[16px] font-semibold tracking-tight">{brand.name.toLowerCase()}</span>
        </a>
        <div className="hidden items-center gap-7 text-[14px] text-fg-2 md:flex">
          <a href="#apps" className="hover:text-fg">Apps</a>
          <a href="#pipeline" className="hover:text-fg">Pipeline</a>
          <a href="#listening" className="hover:text-fg">Listening</a>
          <a href="#hands" className="hover:text-fg">Computer use</a>
          <a href="#status" className="hover:text-fg">Status</a>
        </div>
        <GlassButton asChild material="tinted" className="bg-white text-neutral-950">
          <a href="#join">Join the waitlist</a>
        </GlassButton>
      </nav>
    </header>
  );
}

export function Hero() {
  const { name } = useAssistant();
  const n = displayName(name);
  return (
    <section id="top" className="relative overflow-hidden">
      <Wallpaper />
      <div className="relative mx-auto max-w-6xl px-5 pt-20 md:pt-28">
        <div className="mx-auto max-w-3xl text-center">
          <div className="flex items-center justify-center gap-3">
            <GlassBadge speed={0} className="bg-white text-neutral-950">macOS</GlassBadge>
            <p className="font-mono text-[12px] uppercase tracking-[0.16em] text-fg-2">Voice agent · computer use</p>
          </div>
          <h1 className="mt-6 text-[clamp(40px,6.4vw,76px)] font-medium leading-[1.02] tracking-[-0.045em]">
            Talk to your Mac.
            <br />
            <span className="text-fg-3">It does the clicking.</span>
          </h1>
          <p className="mx-auto mt-6 max-w-xl text-[17px] leading-relaxed text-fg-2 md:text-[18px]">
            Speak in Hinglish, Hindi or English. <span className="text-fg">{n}</span> answers in under a second, works
            across your apps, and asks out loud before anything that sends, deletes or buys.
          </p>
          <div id="join" className="mx-auto mt-9 max-w-md scroll-mt-28">
            <WaitlistForm />
          </div>
          <p className="mt-4 font-mono text-[12px] text-fg-3">
            Apple silicon · voice-to-voice p50 {measured.v2vP50}, measured
          </p>
        </div>

        <div className="mt-16 md:mt-20">
          <Controls />
          <div className="mt-3">
            <Stage />
          </div>
          <p className="mt-4 text-center text-[13px] leading-relaxed text-fg-3">
            The computer-use half is being built now; this shows the behaviour it ships with. Timings are p50s from our logs ({measured.when}).
          </p>
        </div>
      </div>
    </section>
  );
}

function Controls() {
  const { name, setName, color, setColor } = useAssistant();
  return (
    <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-white/10 bg-black/25 px-4 py-2.5 backdrop-blur-md">
      <label className="flex min-w-0 items-center gap-3">
        <span className="font-mono text-[11px] uppercase tracking-[0.14em] text-fg-3">Name it</span>
        <input
          value={name}
          onChange={(e) => setName(e.target.value.slice(0, 18))}
          placeholder="Broski"
          className="w-[150px] rounded-md border border-line-2 bg-bg px-2.5 py-1 text-[14px] text-fg outline-none focus:border-white/30"
          aria-describedby="wake-note"
        />
        <span id="wake-note" className="hidden text-[13px] text-fg-3 sm:inline">
          the name is the wake word: “{displayName(name)}, …”
        </span>
      </label>
      <div className="flex items-center gap-3">
        <span className="font-mono text-[11px] uppercase tracking-[0.14em] text-fg-3">Cursor</span>
        <GlassTabs<CursorColor>
          aria-label="Cursor colour"
          size="sm"
          value={color}
          onValueChange={(v) => v && setColor(v)}
          highlightClassName="bg-neutral-700"
          options={cursorColors.map((c) => ({
            value: c.id,
            "aria-label": c.label,
            icon: <span className="size-2.5 rounded-full" style={{ background: c.hex }} />,
            label: <span className="hidden sm:inline">{c.label}</span>,
          }))}
        />
      </div>
    </div>
  );
}
