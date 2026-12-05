"use client";

import Image from "next/image";
import { GlassButton } from "@/components/liquid-glass/glass-button";
import { GlassTabs } from "@/components/liquid-glass/glass-tabs";
import { brand, cursorColors, measured, type CursorColor } from "@/config/site";
import { displayName, useAssistant } from "../assistant-provider";
import { Stage } from "./stage";
import caravaggio from "@/assets/hero-caravaggio.jpg";
import marble from "@/assets/hero-marble.jpg";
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
          <span className="text-[1rem] font-semibold tracking-tight">{brand.name.toLowerCase()}</span>
        </a>
        <div className="hidden items-center gap-7 text-[0.875rem] text-fg-2 md:flex">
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

/*
  Two hero paintings, same idea: the AI uses the (old) Mac for you while you
  talk. The page uses the marble sculpture; the Caravaggio is kept as an option.
  `mobile` is the phone crop: where the computer and its user are.
*/
const ART = {
  caravaggio: {
    src: caravaggio,
    alt: "An oil painting: an automaton works a vintage computer by candlelight while a man lounges on a daybed, dictating.",
    mobile: "object-[34%_center]",
  },
  marble: {
    src: marble,
    alt: "A marble sculpture in a gallery: a Roman figure reclines and talks while a marble robot beside him works a carved vintage computer.",
    mobile: "object-[94%_center]",
  },
} as const;

export type HeroArt = keyof typeof ART;

export function Hero({ art = "marble" }: { art?: HeroArt }) {
  const a = ART[art];
  const { name } = useAssistant();
  const n = displayName(name);
  return (
    <section id="top" className="relative">
      {/*
        The painting is the hero. Copy sits top-left in the dark band above the
        figures. On phones the painting starts under the form so nothing
        covers the figures.
      */}
      <div className="relative isolate h-[min(100svh,47.5rem)] min-h-[35rem] overflow-hidden md:h-[min(100svh,56.25vw)]">
        <div className="absolute inset-x-0 bottom-0 top-40 -z-10 md:top-0">
        <Image
          src={a.src}
          alt={a.alt}
          fill
          priority
          placeholder="blur"
          sizes="100vw"
          className={`object-cover ${a.mobile} md:object-center`}
        />
        <div aria-hidden className="absolute inset-x-0 top-0 h-24 bg-gradient-to-b from-bg to-transparent md:hidden" />
        </div>
        <div
          aria-hidden
          className="absolute inset-0 -z-10 bg-[linear-gradient(180deg,rgb(10_11_13/0.6),rgb(10_11_13/0)_55%),linear-gradient(0deg,#0a0b0d,rgb(10_11_13/0)_22%)]"
        />
        <div className="mx-auto max-w-6xl px-5 pt-12 md:pt-16">
          <div className="max-w-[40rem]">
            <p className="font-mono text-[0.6875rem] uppercase tracking-[0.16em] text-white/60"><span className="normal-case">macOS</span> · voice agent</p>
            <h1 className="mt-3 text-[clamp(2.375rem,3.8vw,3.625rem)] font-medium leading-[1.02] tracking-[-0.045em]">
              Talk to your Mac.
              <br />
              <span className="text-white/50">It does the clicking.</span>
            </h1>
            <div id="join" className="mt-7 max-w-md scroll-mt-28">
              <WaitlistForm />
            </div>
          </div>
        </div>
      </div>

      <div className="relative mx-auto max-w-6xl px-5 pt-8">
        <div className="flex flex-col gap-3 md:flex-row md:items-end md:justify-between">
          <p className="max-w-xl text-[1.0625rem] leading-relaxed text-fg-2 md:text-[1.125rem]">
            Speak in Hinglish, Hindi or English. <span className="text-fg">{n}</span> answers in under a second, works across
            your apps, and asks out loud before anything that sends, deletes or buys.
          </p>
          <p className="shrink-0 font-mono text-[0.75rem] text-fg-3">Apple silicon · voice-to-voice p50 {measured.v2vP50}, measured</p>
        </div>

        <div className="mt-12 md:mt-16">
          <Controls />
          <div className="mt-3">
            <Stage />
          </div>
          <p className="mt-4 text-center text-[0.8125rem] leading-relaxed text-fg-3">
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
        <span className="font-mono text-[0.6875rem] uppercase tracking-[0.14em] text-fg-3">Name it</span>
        <input
          value={name}
          onChange={(e) => setName(e.target.value.slice(0, 18))}
          placeholder="Broski"
          className="w-[9.375rem] rounded-md border border-line-2 bg-bg px-2.5 py-1 text-[0.875rem] text-fg outline-none focus:border-white/30"
          aria-describedby="wake-note"
        />
        <span id="wake-note" className="hidden text-[0.8125rem] text-fg-3 sm:inline">
          the name is the wake word: “{displayName(name)}, …”
        </span>
      </label>
      <div className="flex items-center gap-3">
        <span className="font-mono text-[0.6875rem] uppercase tracking-[0.14em] text-fg-3">Cursor</span>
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
