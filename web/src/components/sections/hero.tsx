"use client";

import { brand } from "@/config/site";
import { Mascot } from "../mascot";
import { SessionDemo } from "../session-demo";
import { WaitlistForm } from "../waitlist-form";
import { useAssistant } from "../assistant-provider";

export function Nav() {
  const { mascot } = useAssistant();
  return (
    <header className="sticky top-0 z-40 border-b border-line/60 bg-paper/80 backdrop-blur-md">
      <nav className="mx-auto flex h-16 max-w-6xl items-center justify-between px-5">
        <a href="#top" className="flex items-center gap-2" aria-label={`${brand.name} home`}>
          <Mascot id={mascot} size={28} />
          <span className="font-serif text-[24px] leading-none">{brand.name}</span>
        </a>
        <div className="hidden items-center gap-7 text-[14px] text-ink-2 md:flex">
          <a href="#yours" className="hover:text-ink">Make it yours</a>
          <a href="#voice" className="hover:text-ink">Voice</a>
          <a href="#mac" className="hover:text-ink">On your Mac</a>
          <a href="#safety" className="hover:text-ink">Safety</a>
          <a href="#log" className="hover:text-ink">Build log</a>
        </div>
        <a
          href="#join"
          className="rounded-full bg-ink px-4 py-2 text-[14px] font-medium text-paper transition hover:bg-black"
        >
          Join waitlist
        </a>
      </nav>
    </header>
  );
}

export function Hero() {
  return (
    <section id="top" className="relative overflow-hidden">
      <div className="mx-auto grid max-w-6xl items-center gap-14 px-5 pb-20 pt-14 md:pt-20 lg:grid-cols-[1.05fr_1fr] lg:gap-10">
        <div>
          <div className="mb-7 inline-flex items-center gap-2 rounded-full bg-card px-3 py-1.5 text-[13px] text-ink-2 ring-1 ring-line">
            <span className="size-1.5 animate-pulse-dot rounded-full bg-signal" />
            Being built in public · first builds go to the waitlist
          </div>
          <h1 className="font-serif text-[clamp(64px,10vw,128px)] leading-[0.9] tracking-[-0.02em]">
            Bas <em className="text-signal">bolo.</em>
          </h1>
          <p className="mt-7 max-w-xl text-[19px] leading-relaxed text-ink-2 md:text-[21px]">
            A voice assistant for your Mac that you talk to in Hinglish. It answers in under a
            second, does the clicking for you, and goes by{" "}
            <span className="text-ink">whatever name you give it.</span>
          </p>
          <div id="join" className="mt-9 scroll-mt-28">
            <WaitlistForm />
          </div>
          <dl className="mt-10 grid max-w-md grid-cols-3 gap-4 border-t border-line pt-6">
            {[
              ["0.64 s", "median reply"],
              ["5 ms", "to stop when cut off"],
              ["Hinglish", "both ways"],
            ].map(([v, l]) => (
              <div key={l}>
                <dt className="sr-only">{l}</dt>
                <dd className="font-mono text-[17px] text-ink">{v}</dd>
                <dd className="mt-0.5 text-[12.5px] text-ink-3">{l}</dd>
              </div>
            ))}
          </dl>
        </div>
        <div className="lg:pl-6">
          <SessionDemo />
        </div>
      </div>
    </section>
  );
}

export function Modes() {
  const modes = [
    {
      k: "Talk",
      line: "“Yeh error kya hai?”",
      body: "Ask anything, out loud, in the mix of Hindi and English you already use. Cut in whenever you like.",
    },
    {
      k: "Do",
      line: "“Chrome mein flights khol do.”",
      body: "It opens apps, sets reminders, runs the fix in Terminal and drafts the message. You stay in your chair.",
    },
    {
      k: "Dictate",
      line: "“Likho: meeting 11 baje shift ho gayi.”",
      body: "Speak into any text box on your Mac and it types clean text, in the language you spoke.",
    },
  ];
  return (
    <section className="border-y border-line bg-card/60">
      <div className="mx-auto grid max-w-6xl divide-y divide-line px-5 md:grid-cols-3 md:divide-x md:divide-y-0">
        {modes.map((m, i) => (
          <div key={m.k} className="py-10 md:px-8 md:first:pl-0 md:last:pr-0">
            <div className="flex items-baseline justify-between">
              <h2 className="font-serif text-[40px] leading-none">{m.k}</h2>
              <span className="font-mono text-[12px] text-ink-3">0{i + 1}</span>
            </div>
            <p className="mt-4 font-serif text-[20px] italic text-signal">{m.line}</p>
            <p className="mt-3 text-[15.5px] leading-relaxed text-ink-2">{m.body}</p>
          </div>
        ))}
      </div>
    </section>
  );
}
