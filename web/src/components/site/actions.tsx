"use client";

// Room V: what the agent does today. A Finder window shows a real background
// job (numbers from docs/analysis/2026-12-10-agent-lane-evals.md); the list
// beside it is the fast lane, each with the time the action itself took live.

import { ChevronLeft, ChevronRight, List, Search } from "lucide-react";
import texture from "@/assets/marble/texture.jpg";
import { actions } from "@/config/site";
import { displayName, useAssistant } from "../assistant-provider";
import { SYSTEM_FONT, TrafficLights } from "./mac";
import { GLASS, Reveal, Room, WALL } from "./room";

export function Actions() {
  const { name, hex } = useAssistant();
  const n = displayName(name);
  return (
    <section className={`relative isolate py-24 md:py-32 ${WALL}`}>
      <div className="mx-auto max-w-[1320px] px-5 md:px-[4vw]">
        <Room id="actions" no="V" name="Actions" title="Say it." accent="It gets done.">
          Quick jobs take about a second. Longer ones go to a background agent, and you keep talking while it
          works.
        </Room>

        <div className="mt-12 grid gap-4 lg:grid-cols-[1.1fr_1fr] [&>*]:min-w-0">
          {/* the background agent, on stone */}
          <Reveal className="h-full">
            <div
              className="relative flex h-full flex-col overflow-hidden rounded-[24px] bg-stone p-5 text-ink md:p-7"
              style={{ backgroundImage: `linear-gradient(rgb(236 232 225 / 0.72), rgb(236 232 225 / 0.72)), url(${texture.src})`, backgroundSize: "cover" }}
            >
              <div className="text-[19px] font-medium leading-none tracking-[-0.03em]">Background agent</div>
              <div className="mt-1.5 text-[13px] text-ink/60">anything without a button: compress, convert, rename, draft</div>

              <div className="my-7">
                <p className="text-[14.5px] leading-snug">
                  <span className="text-ink/50">you:</span> “is PDF ko chhota kar do”
                </p>
                <Finder />
                <p className="mt-4 w-fit rounded-[18px] bg-[#111214] px-4 py-2.5 text-[14px] leading-snug" style={{ color: hex }}>
                  {n}: PDF compress ho gayi, 2.8 MB se 965 KB, usi folder mein.
                </p>
              </div>

              <div className="mt-auto flex flex-wrap items-baseline gap-x-3 gap-y-1 border-t border-ink/15 pt-5">
                <span className="whitespace-nowrap font-mono text-[26px] tracking-tight">{actions.agent.value}</span>
                <span className="text-[12.5px] leading-snug text-ink/60">{actions.agent.note}</span>
              </div>
            </div>
          </Reveal>

          {/* the fast lane */}
          <Reveal delay={0.08} className="h-full">
            <div className={`${GLASS} flex h-full flex-col p-5 md:p-7`}>
              <div className="text-[19px] font-medium leading-none tracking-[-0.03em]">Quick jobs</div>
              <div className="mt-1.5 text-[13px] text-fg-3">and how long each action took</div>

              <ul className="my-5">
                {actions.quick.map((a) => (
                  <li key={a.does} className="flex items-center justify-between gap-4 border-t border-white/[0.07] py-3 first:border-t-0">
                    <span className="min-w-0">
                      <span className="block text-[15px] leading-snug tracking-[-0.01em]">“{a.say}”</span>
                      <span className="block text-[12.5px] leading-snug text-fg-3">{a.does}</span>
                    </span>
                    <span className="shrink-0 font-mono text-[12.5px] text-stone-2">{a.ms}</span>
                  </li>
                ))}
              </ul>

              <div className="mt-auto flex flex-wrap items-baseline gap-x-3 gap-y-1 border-t border-white/[0.08] pt-5">
                <span className="whitespace-nowrap font-mono text-[26px] tracking-tight">{actions.turn.value}</span>
                <span className="text-[12.5px] leading-snug text-fg-3">{actions.turn.note}</span>
              </div>
            </div>
          </Reveal>
        </div>

        <Reveal className="mt-8">
          <ul className="grid gap-x-10 gap-y-5 sm:grid-cols-3">
            {actions.rules.map((r) => (
              <li key={r.k} className="text-[14px] leading-relaxed text-fg-2">
                <span className="text-fg">{r.k}</span> {r.v}
              </li>
            ))}
          </ul>
        </Reveal>
      </div>
    </section>
  );
}

// Finder in list view, with the icons macOS itself draws (public/mac).
const FILES = [
  { name: "receipts", icon: "folder", date: "2 Dec 2026 at 6:20 PM", size: "--", kind: "Folder" },
  { name: "scan.pdf", icon: "doc", date: "Today at 2:38 AM", size: "2.8 MB", kind: "PDF document" },
  { name: "scan-compressed.pdf", icon: "doc", date: "Today at 2:39 AM", size: "965 KB", kind: "PDF document", made: true },
];

function Finder() {
  const cols = "grid grid-cols-[minmax(0,1fr)_64px] gap-3 px-3 sm:grid-cols-[minmax(0,1fr)_150px_64px_96px]";
  return (
    <div
      className="mt-4 overflow-hidden rounded-[10px] bg-white text-[12px] text-[#1d1d1f] shadow-[0_0_0_0.5px_rgb(0_0_0/0.22),0_18px_48px_-8px_rgb(0_0_0/0.32)]"
      style={{ fontFamily: SYSTEM_FONT }}
    >
      <div className="flex h-[44px] items-center gap-4 bg-[#f6f6f6] px-[14px]">
        <TrafficLights />
        <span className="flex items-center gap-2 text-black/55">
          <ChevronLeft size={17} strokeWidth={2} />
          <ChevronRight size={17} strokeWidth={2} className="opacity-40" />
        </span>
        <span className="text-[14px] font-bold">Documents</span>
        <span className="ml-auto flex items-center gap-4 text-black/55">
          <List size={16} strokeWidth={2} />
          <Search size={15} strokeWidth={2} />
        </span>
      </div>
      <div className={`${cols} h-[24px] items-center border-y border-black/[0.09] text-[11px] text-black/55`}>
        <span>Name</span>
        <span className="hidden sm:block">Date Modified</span>
        <span className="text-right">Size</span>
        <span className="hidden sm:block">Kind</span>
      </div>
      <div className="pb-3 pt-1">
        {FILES.map((f) => (
          <div key={f.name} className={`${cols} mx-[6px] h-[26px] items-center rounded-[5px] !px-[6px] ${f.made ? "bg-[#0a64d8] text-white" : ""}`}>
            <span className="flex min-w-0 items-center gap-2">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src={`/mac/${f.icon}.png`} alt="" width={16} height={16} className="shrink-0 [filter:drop-shadow(0_0_0.5px_rgb(0_0_0/0.75))]" />
              <span className="truncate">{f.name}</span>
            </span>
            <span className={`hidden truncate sm:block ${f.made ? "" : "text-black/50"}`}>{f.date}</span>
            <span className={`text-right tabular-nums ${f.made ? "" : "text-black/50"}`}>{f.size}</span>
            <span className={`hidden truncate sm:block ${f.made ? "" : "text-black/50"}`}>{f.kind}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
