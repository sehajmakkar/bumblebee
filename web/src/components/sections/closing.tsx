"use client";

import { ArrowRight, Plus } from "lucide-react";
import { brand, buildLog, faqs } from "@/config/site";
import { Mascot } from "../mascot";
import { WaitlistForm } from "../waitlist-form";
import { displayName, useAssistant } from "../assistant-provider";

export function BuildLog() {
  return (
    <section id="log" className="mx-auto max-w-6xl px-5 py-24 md:py-32">
      <div className="flex flex-wrap items-end justify-between gap-6">
        <div className="max-w-2xl">
          <p className="font-mono text-[12px] uppercase tracking-[0.14em] text-ink-3">Built in public</p>
          <h2 className="mt-4 font-serif text-[clamp(44px,6vw,72px)] leading-[0.95] tracking-[-0.01em]">
            Every number, <em>as it happened.</em>
          </h2>
        </div>
        <a
          href={brand.x}
          className="group inline-flex items-center gap-2 rounded-full px-4 py-2 text-[14px] ring-1 ring-line transition hover:bg-card"
        >
          Follow the build on X
          <ArrowRight className="size-4 transition group-hover:translate-x-0.5" />
        </a>
      </div>

      <ol className="relative mt-14 grid gap-4 md:grid-cols-4">
        {buildLog.map((d, i) => {
          const next = i === buildLog.length - 1;
          return (
            <li
              key={d.day}
              className={`flex flex-col rounded-[24px] p-6 ${next ? "border border-dashed border-ink/25" : "bg-card ring-1 ring-line"}`}
            >
              <div className="flex items-center justify-between font-mono text-[12px] text-ink-3">
                <span>{d.day}</span>
                <span>{d.date}</span>
              </div>
              <h3 className="mt-5 font-serif text-[26px] leading-tight">{d.title}</h3>
              <p className="mt-2 text-[14.5px] leading-relaxed text-ink-2">{d.body}</p>
              <div className={`mt-auto pt-6 font-mono text-[15px] ${next ? "text-ink-3" : "text-signal"}`}>
                {d.stat}
              </div>
            </li>
          );
        })}
      </ol>
    </section>
  );
}

export function Faq() {
  return (
    <section className="border-t border-line">
      <div className="mx-auto grid max-w-6xl gap-10 px-5 py-24 md:grid-cols-[0.8fr_1.2fr] md:py-28">
        <h2 className="font-serif text-[clamp(40px,5vw,60px)] leading-[0.95]">
          Sawaal? <em>Jawaab.</em>
        </h2>
        <div className="divide-y divide-line border-y border-line">
          {faqs.map((f) => (
            <details key={f.q} className="group py-5">
              <summary className="flex cursor-pointer list-none items-center justify-between gap-6 text-[17px] font-medium [&::-webkit-details-marker]:hidden">
                {f.q}
                <Plus className="size-5 shrink-0 text-ink-3 transition group-open:rotate-45" />
              </summary>
              <p className="mt-3 max-w-xl text-[15.5px] leading-relaxed text-ink-2">{f.a}</p>
            </details>
          ))}
        </div>
      </div>
    </section>
  );
}

export function FinalCta() {
  const { name, mascot } = useAssistant();
  const n = displayName(name);
  return (
    <section className="px-5 pb-10">
      <div className="mx-auto flex max-w-6xl flex-col items-center rounded-[36px] bg-night px-6 py-20 text-center text-paper md:py-28">
        <Mascot id={mascot} size={88} speaking />
        <h2 className="mt-8 max-w-3xl font-serif text-[clamp(44px,7vw,88px)] leading-[0.95] tracking-[-0.01em]">
          {n} is almost ready <em className="text-signal">to listen.</em>
        </h2>
        <p className="mt-5 max-w-md text-[17px] text-white/60">
          Get the first build. You&apos;ll hear from us once, when it&apos;s ready.
        </p>
        <div className="mt-9 flex w-full justify-center">
          <WaitlistForm tone="dark" />
        </div>
      </div>
    </section>
  );
}

export function Footer() {
  return (
    <footer className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-5 pb-10 pt-6 text-[13px] text-ink-3">
      <span>
        <span className="font-serif text-[18px] text-ink">{brand.name}</span> · a voice assistant for
        the Mac, built in public
      </span>
      <span className="font-mono">Dec 2026 · first build in progress</span>
    </footer>
  );
}
