"use client";

import { motion } from "motion/react";
import type { ComponentType, SVGProps } from "react";
import { numbers } from "@/config/site";
import { useAssistant } from "../assistant-context";
import { IconBolt, IconChat, IconCursor, IconEye, IconMic, IconPen, IconShield, IconSparkle, IconStop } from "../icons";

type Status = "works" | "building" | "planned";

const STATUS: Record<Status, { label: string; dot: string }> = {
  works: { label: "Works today", dot: "bg-emerald-500" },
  building: { label: "In the build", dot: "bg-honey-deep" },
  planned: { label: "Planned", dot: "bg-ink/30" },
};

type Card = { Icon: ComponentType<SVGProps<SVGSVGElement>>; title: string; body: string; status: Status; proof?: string };

export function Features() {
  const { display } = useAssistant();

  const voice: Card[] = [
    { Icon: IconBolt, title: "Answers in under a second", body: "Streaming speech, a fast model and a voice that starts talking at the first clause.", status: "works", proof: `${numbers.v2vP50} ms p50 · ${numbers.v2vP95} ms p95` },
    { Icon: IconStop, title: "Talk over it", body: "Start speaking and it goes quiet. Apple's echo cancellation keeps it from hearing itself.", status: "works", proof: `${numbers.bargeIn} ms to silence · ${numbers.interruptions} stopped` },
    { Icon: IconChat, title: "Waits through “मतलब…”", body: "Turn-taking tuned for Indian pauses and fillers, so it doesn't jump in while you think.", status: "building" },
    { Icon: IconPen, title: "Dictation anywhere", body: `Hold a key, talk in Hinglish, and ${display} types it into any app, in the script you want.`, status: "planned" },
  ];
  const hands: Card[] = [
    { Icon: IconEye, title: "Sees what you see", body: "The app you're in, the window, your selection, and a screenshot when the question needs it.", status: "building" },
    { Icon: IconCursor, title: "Does it on your Mac", body: "Opens apps, sets reminders from “कल शाम पाँच बजे”, searches the web, types the fix into Terminal.", status: "building" },
    { Icon: IconShield, title: "Asks before it sends", body: "Anything that sends, deletes, buys or posts gets read back out loud. Only a clear yes goes through.", status: "building" },
    { Icon: IconSparkle, title: "Your name, your mascot", body: "Wake word, menu bar and voice all follow the name you pick. Bumblebee is just the default.", status: "planned" },
  ];

  return (
    <section id="does" className="mx-auto max-w-6xl px-5 py-28">
      <div className="flex flex-col justify-between gap-6 md:flex-row md:items-end">
        <div className="max-w-2xl">
          <p className="font-mono text-[12px] uppercase tracking-[0.18em] text-ink/50">What it does</p>
          <h2 className="mt-3 font-display text-[clamp(34px,4.6vw,60px)] font-extrabold leading-[1.02] tracking-[-0.04em]">
            A voice first. <span className="text-muted">Then a pair of hands.</span>
          </h2>
        </div>
        <ul className="flex gap-4 text-[13px] text-ink/60">
          {(Object.keys(STATUS) as Status[]).map((s) => (
            <li key={s} className="flex items-center gap-1.5">
              <span className={`size-2 rounded-full ${STATUS[s].dot}`} /> {STATUS[s].label}
            </li>
          ))}
        </ul>
      </div>

      <Group title="Voice" Icon={IconMic} cards={voice} />
      <Group title="Computer use" Icon={IconCursor} cards={hands} />
    </section>
  );
}

function Group({ title, Icon, cards }: { title: string; Icon: Card["Icon"]; cards: Card[] }) {
  return (
    <div className="mt-14">
      <p className="mb-4 flex items-center gap-2 font-display text-[15px] font-bold">
        <Icon className="size-4" /> {title}
      </p>
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {cards.map((c, i) => (
          <motion.article
            key={c.title}
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, margin: "-10% 0px" }}
            transition={{ type: "spring", stiffness: 260, damping: 26, delay: i * 0.06 }}
            whileHover={{ y: -4 }}
            className="flex flex-col rounded-[22px] bg-white p-5 ring-1 ring-ink/[.06] transition-shadow hover:shadow-[0_20px_40px_-24px_rgba(20,19,17,.4)]"
          >
            <span className="grid size-10 place-items-center rounded-xl bg-paper text-ink">
              <c.Icon className="size-5" />
            </span>
            <h3 className="mt-5 font-display text-[19px] font-bold leading-tight tracking-[-0.02em]">{c.title}</h3>
            <p className="mt-2 flex-1 text-[14.5px] leading-relaxed text-ink/60">{c.body}</p>
            <div className="mt-5 flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center gap-1.5 rounded-full bg-paper px-2.5 py-1 text-[12px] text-ink/70">
                <span className={`size-1.5 rounded-full ${STATUS[c.status].dot}`} /> {STATUS[c.status].label}
              </span>
              {c.proof ? <span className="font-mono text-[11.5px] text-ink/50">{c.proof}</span> : null}
            </div>
          </motion.article>
        ))}
      </div>
    </div>
  );
}
