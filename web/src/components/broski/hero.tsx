"use client";

import { Check } from "lucide-react";
import { CurlyArrow, Microphone } from "trazo-stickers";
import { brand, partners } from "@/config/site";
import { displayName, useAssistant } from "../assistant-provider";
import { Clouds } from "./scenery";
import { PartnerSticker } from "./stickers";
import { WaitlistForm } from "./waitlist-form";

export function Nav() {
  const { partner } = useAssistant();
  return (
    <header className="sticky top-0 z-40">
      <nav className="mx-auto mt-3 flex h-14 max-w-6xl items-center justify-between rounded-2xl border border-line bg-white/75 px-4 backdrop-blur-md md:px-5">
        <a href="#top" className="flex items-center gap-1.5" aria-label={`${brand.name} home`}>
          <PartnerSticker id={partner} size={30} />
          <span className="font-display text-[24px] leading-none tracking-tight">broski</span>
        </a>
        <div className="hidden items-center gap-7 text-[14px] text-ink-2 md:flex">
          <a href="#pick" className="hover:text-ink">Pick yours</a>
          <a href="#does" className="hover:text-ink">What it does</a>
          <a href="#safe" className="hover:text-ink">Safety</a>
          <a href="#faq" className="hover:text-ink">FAQ</a>
        </div>
        <a href="#join" className="rounded-xl bg-ink px-4 py-2 text-[14px] font-semibold text-white transition hover:bg-black">
          Get early access
        </a>
      </nav>
    </header>
  );
}

/* Inline chips that sit inside the headline, Cal.com style. */
function Chip({ children, className = "", tilt = 0 }: { children: React.ReactNode; className?: string; tilt?: number }) {
  return (
    <span
      className={`mx-[0.1em] inline-flex h-[0.8em] -translate-y-[0.05em] items-center rounded-[0.2em] align-middle shadow-[0_10px_30px_-10px_rgb(0_0_0/0.35)] ${className}`}
      style={{ rotate: `${tilt}deg` }}
    >
      {children}
    </span>
  );
}

function VoiceChip() {
  const bars = [0.5, 0.9, 0.6, 1, 0.7, 0.4, 0.85, 0.55];
  return (
    <Chip className="gap-[0.12em] bg-ink px-[0.18em]" tilt={-3}>
      <Microphone size={60} className="h-[0.62em] w-[0.62em]" />
      <span className="flex h-[0.42em] items-center gap-[0.05em]" aria-hidden>
        {bars.map((b, i) => (
          <span
            key={i}
            className="block h-full w-[0.055em] origin-center animate-wave rounded-full bg-[#ff8ab3]"
            style={{ animationDelay: `${i * 0.09}s`, height: `${b * 100}%` }}
          />
        ))}
      </span>
    </Chip>
  );
}

function PartnerChip() {
  const { partner } = useAssistant();
  return (
    <a href="#pick" aria-label="Pick your broski" className="contents">
      <Chip className="bg-white px-[0.06em] transition hover:rotate-0" tilt={4}>
        <PartnerSticker id={partner} size={120} className="h-[0.8em] w-[0.8em]" />
      </Chip>
    </a>
  );
}

function DoneChip() {
  return (
    <Chip className="flex-col items-start justify-center gap-[0.06em] bg-white px-[0.22em] py-[0.08em] text-left" tilt={-2}>
      <span className="font-sans text-[0.15em] font-semibold leading-none tracking-normal text-ink-3">to Rahul · Slack</span>
      <span className="flex items-center gap-[0.08em] rounded-[0.12em] bg-[#e8f7ea] px-[0.12em] py-[0.05em] font-sans text-[0.2em] font-bold leading-none tracking-normal text-[#1f7a2c]">
        <Check className="h-[1em] w-[1em]" strokeWidth={3} /> Sent
      </span>
    </Chip>
  );
}

export function Hero() {
  const { name, partner } = useAssistant();
  const n = displayName(name);
  const p = partners.find((x) => x.id === partner)!;
  return (
    <section id="top" className="relative -mt-[4.25rem] overflow-hidden bg-[linear-gradient(#bfe3ff,#e6f3ff_55%,#f4f3ef)] pt-[4.25rem]">
      <Clouds />
      <div className="relative mx-auto max-w-6xl px-5 pb-24 pt-20 text-center md:pt-28">
        <div className="mx-auto inline-flex items-center gap-2 rounded-xl border border-line bg-white/80 p-1 pr-3 text-[14px] backdrop-blur">
          <span className="rounded-lg bg-ink px-2 py-0.5 text-[12px] font-semibold uppercase tracking-wide text-white">New</span>
          Waitlist open · built in public, day by day
        </div>

        <h1 className="mt-9 font-display text-[clamp(46px,8.2vw,116px)] leading-[1.02] tracking-[-0.035em]">
          Bol <VoiceChip /> de,
          <br />
          <span className="break-words">{n}</span> <PartnerChip /> kar <DoneChip /> dega.
        </h1>

        <p className="mx-auto mt-8 max-w-2xl text-[19px] leading-relaxed text-ink-2 md:text-[21px]">
          Your voice buddy for the Mac. Talk in Hinglish, it answers in under a second and does the
          clicking for you.
        </p>

        <div id="join" className="mx-auto mt-10 flex max-w-xl scroll-mt-32 justify-center">
          <WaitlistForm />
        </div>
        <p className="mt-4 text-[14px] text-ink-3">Mac only · Hinglish, Hindi or English · one email when it’s ready</p>

        <div className="relative mx-auto mt-14 flex w-fit items-center gap-3 font-hand text-[26px] text-ink-2">
          <span>
            that&apos;s {p.label.toLowerCase()} up there. pick yours
          </span>
          <CurlyArrow size={54} rotate={70} />
        </div>
      </div>
    </section>
  );
}
