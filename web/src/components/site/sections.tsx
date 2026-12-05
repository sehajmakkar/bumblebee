"use client";


import { ArrowRight, Check, Hand, Lock, ShieldCheck, Volume2, X } from "lucide-react";
import {
  GlassAccordion,
  GlassAccordionContent,
  GlassAccordionItem,
  GlassAccordionTrigger,
} from "@/components/liquid-glass/glass-accordion";
import { GlassSlideToConfirm } from "@/components/liquid-glass/glass-slide-to-confirm";
import { brand, faqs, measured } from "@/config/site";
import { displayName, useAssistant } from "../assistant-provider";
import { Logo } from "./hero";
import { PanelLabel } from "./stage";
import { Wallpaper } from "./wallpaper";
import { WaitlistForm } from "./waitlist-form";

function SectionHead({ id, eyebrow, title, dim, children }: { id: string; eyebrow: string; title: string; dim?: string; children?: React.ReactNode }) {
  return (
    <div id={id} className="scroll-mt-20">
      <p className="font-mono text-[0.75rem] uppercase tracking-[0.16em] text-fg-3">{eyebrow}</p>
      <h2 className="mt-4 max-w-3xl text-[clamp(1.875rem,4.2vw,3rem)] font-medium leading-[1.06] tracking-[-0.035em]">
        {title} {dim && <span className="text-fg-3">{dim}</span>}
      </h2>
      {children && <div className="mt-5 max-w-2xl text-[1rem] leading-relaxed text-fg-2">{children}</div>}
    </div>
  );
}

/* ---------------- Pipeline ---------------- */

type Node = { k: string; title: string; sub: string; ms?: string };
const voicePath: Node[] = [
  { k: "in", title: "Mic", sub: "48 kHz" },
  { k: "aec", title: "Apple VPIO", sub: "echo cancel · 48→16 kHz" },
  { k: "turn", title: "Turn detection", sub: "Silero VAD + Smart Turn v3 + Hinglish rules", ms: "204" },
  { k: "stt", title: "Speech to text", sub: "Sarvam saaras:v4 · codemix", ms: "185" },
  { k: "llm", title: "LLM", sub: "Groq qwen3.8-27b · reasoning off", ms: "142" },
  { k: "tts", title: "Text to speech", sub: "Cartesia sonic-3.6 · voice Dev", ms: "117" },
  { k: "out", title: "Speaker", sub: "flushed on barge-in" },
];

export function Pipeline() {
  const total = measured.split.reduce((a, s) => a + s.ms, 0);
  const shades = ["#3a3d44", "#565a63", "#7a7f8a", "#c6f36d", "#9ec95a", "#e7f9c4"];
  return (
    <section className="border-t border-line py-24 md:py-32">
      <div className="mx-auto max-w-6xl px-5">
        <SectionHead id="pipeline" eyebrow="01 · Pipeline" title="One spoken turn." dim={`${measured.v2vP50} from your last word to its first.`}>
          Everything streams. The transcript is ready while the turn check runs, the LLM&apos;s first sentence goes to
          speech before the rest is written, and screen context is fetched off the critical path.
        </SectionHead>

        {/* Voice path */}
        <div className="mt-14 overflow-x-auto rounded-2xl border border-line bg-bg-2">
          <div className="grid-bg min-w-[57.5rem] p-6">
            <div className="grid grid-cols-7 gap-7">
              {voicePath.map((n, i) => (
                <div
                  key={n.k}
                  className={`relative flex min-h-[9.25rem] flex-col rounded-lg border p-3 ${n.k === "llm" ? "border-signal/50 bg-signal/[0.06]" : "border-line-2 bg-bg"}`}
                >
                  <span className="font-mono text-[0.6562rem] uppercase tracking-wider text-fg-3">{String(i + 1).padStart(2, "0")}</span>
                  <span className="mt-2 text-[0.875rem] font-medium leading-tight">{n.title}</span>
                  <span className="mt-1 text-[0.75rem] leading-snug text-fg-3">{n.sub}</span>
                  {n.ms && <span className="mt-auto pt-3 font-mono text-[0.75rem] text-signal">{n.ms} ms</span>}
                  {i < voicePath.length - 1 && <Wire />}
                  {n.k === "llm" && <span className="absolute left-1/2 top-full h-6 w-px bg-white/20" aria-hidden />}
                </div>
              ))}
            </div>

            {/* Branches off the LLM: context feeds it, the executor runs its tool calls */}
            <div className="mt-6 grid grid-cols-7 gap-7">
              <div className="col-span-3 col-start-3">
                <Branch title="Screen context → LLM" tag="off the critical path" items={["app + window", "selection", "AX tree", "screenshot on ask"]} />
              </div>
              <div className="col-span-2 col-start-6">
                <Branch title="LLM → Executor" tag="risk gate first" items={["AppleScript", "Accessibility", "Browser CDP", "Vision, last"]} />
              </div>
            </div>
            <p className="mt-6 font-mono text-[0.7188rem] text-fg-3">
              barge-in: VAD hears you while it talks → LLM and TTS cancelled, speaker buffer flushed · {measured.bargeIn} VAD→silence
            </p>
          </div>
        </div>

        {/* Latency split */}
        <div className="mt-6 rounded-2xl border border-line bg-bg-2 p-6">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <PanelLabel>Where the time goes · p50 per stage</PanelLabel>
            <span className="font-mono text-[0.75rem] text-fg-3">voice-to-voice p50 {measured.v2vP50} · p95 {measured.v2vP95}</span>
          </div>
          <div className="mt-5 flex h-11 overflow-hidden rounded-md">
            {measured.split.map((s, i) => (
              <div
                key={s.id}
                className="relative h-full border-r border-bg last:border-r-0"
                style={{ width: `${(s.ms / total) * 100}%`, background: shades[i], minWidth: 4 }}
                title={`${s.label}: ${s.ms} ms`}
              />
            ))}
          </div>
          <div className="mt-5 grid grid-cols-2 gap-x-6 gap-y-4 sm:grid-cols-3 lg:grid-cols-6">
            {measured.split.map((s, i) => (
              <div key={s.id} className="border-l border-line-2 pl-3">
                <div className="flex items-center gap-2">
                  <span className="size-2 rounded-sm" style={{ background: shades[i] }} />
                  <span className="font-mono text-[1.125rem] tracking-tight">{s.ms}<span className="text-[0.75rem] text-fg-3"> ms</span></span>
                </div>
                <div className="mt-1 text-[0.8125rem]">{s.label}</div>
                <div className="text-[0.75rem] text-fg-3">{s.sub}</div>
              </div>
            ))}
          </div>
          <p className="mt-6 text-[0.8125rem] text-fg-3">
            Measured {measured.when}. The silence wait is counted, not hidden: V2V starts at your actual last word. Day 2 was 4.7 s.
          </p>
        </div>
      </div>
    </section>
  );
}

function Wire() {
  return (
    <svg className="absolute left-full top-1/2 w-[1.75rem] -translate-y-1/2" height="10" viewBox="0 0 28 10" aria-hidden>
      <line x1="0" y1="5" x2="28" y2="5" stroke="rgb(255 255 255 / 0.25)" strokeWidth="1.5" strokeDasharray="4 4" className="animate-flow" />
    </svg>
  );
}

function Branch({ title, tag, items }: { title: string; tag: string; items: string[] }) {
  return (
    <div className="relative rounded-lg border border-line-2 bg-bg p-3">
      <div className="flex items-center justify-between">
        <span className="text-[0.875rem] font-medium">{title}</span>
        <span className="font-mono text-[0.6562rem] uppercase tracking-wider text-fg-3">{tag}</span>
      </div>
      <div className="mt-2 flex flex-wrap gap-1.5">
        {items.map((x) => (
          <span key={x} className="rounded border border-line px-1.5 py-[0.125rem] font-mono text-[0.6875rem] text-fg-2">{x}</span>
        ))}
      </div>
    </div>
  );
}

/* ---------------- Listening ---------------- */

export function Listening() {
  return (
    <section className="border-t border-line py-24 md:py-32">
      <div className="mx-auto max-w-6xl px-5">
        <SectionHead id="listening" eyebrow="02 · Listening" title="It waits through “matlab…”" dim="and stops the moment you talk.">
          Indian speech pauses mid-thought on fillers. A plain silence timer cuts you off there. Broski treats a pause after
          “matlab”, “woh”, “haan toh” as a hold, and treats your voice over its own as a stop.
        </SectionHead>

        <div className="mt-14 grid gap-4 md:grid-cols-2">
          <Card
            label="Endpointing"
            stat="≤ 5%"
            statNote="false cut-off target, being measured on 100 real commands"
          >
            <Timeline
              rows={[
                { who: "you", segs: [[0, 30, "Rahul ko bol de"], [42, 56, "matlab…", true], [66, 96, "kal 11 baje milte hain"]] },
              ]}
              marks={[
                { at: 36, label: "pause · hold", tone: "dim" },
                { at: 60, label: "pause · hold", tone: "dim" },
                { at: 98, label: "end of turn", tone: "hot" },
              ]}
            />
          </Card>
          <Card label="Barge-in" stat={measured.bargeIn} statNote={`VAD → silence · ${measured.interruptions} interruptions stopped it`}>
            <Timeline
              rows={[
                { who: "agent", segs: [[0, 62, "Port 3000 pe pehle se ek server…", false, true]] },
                { who: "you", segs: [[60, 74, "ruko"]] },
              ]}
              marks={[{ at: 62, label: "flushed", tone: "hot" }]}
            />
          </Card>
        </div>
      </div>
    </section>
  );
}

function Card({ label, stat, statNote, children }: { label: string; stat: string; statNote: string; children: React.ReactNode }) {
  return (
    <div className="flex flex-col rounded-2xl border border-line bg-bg-2 p-6">
      <PanelLabel>{label}</PanelLabel>
      <div className="mt-6">{children}</div>
      <div className="mt-8 flex items-baseline gap-3 border-t border-line pt-5">
        <span className="font-mono text-[1.75rem] tracking-tight">{stat}</span>
        <span className="text-[0.8125rem] text-fg-3">{statNote}</span>
      </div>
    </div>
  );
}

type Seg = [from: number, to: number, text: string, filler?: boolean, bot?: boolean];
function Timeline({ rows, marks }: { rows: { who: string; segs: Seg[] }[]; marks: { at: number; label: string; tone: "dim" | "hot" }[] }) {
  return (
    <div className="relative pb-7">
      <div className="space-y-3">
        {rows.map((r) => (
          <div key={r.who} className="flex items-center gap-3">
            <span className="w-[2.75rem] shrink-0 text-right font-mono text-[0.6875rem] uppercase tracking-wider text-fg-3">{r.who}</span>
            <div className="relative h-9 flex-1 rounded-md bg-bg">
              {r.segs.map(([a, b, text, filler, bot]) => (
                <div
                  key={text}
                  className={`absolute inset-y-1 flex items-center overflow-hidden rounded px-2 text-[0.75rem] ${filler ? "border border-dashed border-white/25 text-fg-3" : bot ? "bg-signal/15 text-signal" : "bg-white/10 text-fg"}`}
                  style={{ left: `${a}%`, width: `${b - a}%` }}
                >
                  <span className="truncate">{text}</span>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
      {marks.map((m) => (
        <div key={m.label + m.at} className="absolute bottom-0 top-0" style={{ left: `calc(56px + (100% - 56px) * ${m.at / 100})` }}>
          <div className={`h-[calc(100%-1.375rem)] w-px ${m.tone === "hot" ? "bg-signal" : "bg-white/20"}`} />
          <span
            className={`absolute bottom-0 whitespace-nowrap font-mono text-[0.6562rem] ${m.at > 90 ? "right-0" : "-translate-x-1/2"} ${m.tone === "hot" ? "text-signal" : "text-fg-3"}`}
          >
            {m.label}
          </span>
        </div>
      ))}
    </div>
  );
}

/* ---------------- Hands (computer use) ---------------- */

const tiers = [
  { n: "01", title: "Native", sub: "AppleScript, app APIs", note: "Fast and exact. Reminders, Calendar, Music, Finder.", code: 'tell app "Reminders" to make new reminder' },
  { n: "02", title: "Accessibility", sub: "AX tree via pyobjc", note: "Reads and presses real buttons by role and label.", code: 'AXButton "Send" → AXPress' },
  { n: "03", title: "Browser", sub: "Playwright over CDP", note: "Your own Chrome, your logins, DOM-level clicks.", code: "page.get_by_role('button', name='Post')" },
  { n: "04", title: "Vision", sub: "screenshot + model", note: "Last resort, when nothing else exposes the control.", code: "click(412, 388)  # low confidence → ask" },
];

export function Hands() {
  const { name } = useAssistant();
  const n = displayName(name);
  return (
    <section className="border-t border-line py-24 md:py-32">
      <div className="mx-auto max-w-6xl px-5">
        <SectionHead id="hands" eyebrow="03 · Computer use" title="Cheapest reliable path first." dim="Pixels last.">
          A screenshot agent clicks where it thinks a button is. {n} asks the app first, then the accessibility tree, then the
          browser, and only falls back to vision when nothing else can see the control.
        </SectionHead>

        <div className="mt-14 grid overflow-hidden rounded-2xl border border-line bg-line sm:grid-cols-2 lg:grid-cols-4" style={{ gap: 1 }}>
          {tiers.map((t) => (
            <div key={t.n} className="flex flex-col bg-bg-2 p-5">
              <span className="font-mono text-[0.6875rem] text-fg-3">{t.n}</span>
              <span className="mt-6 text-[1.125rem] font-medium tracking-tight">{t.title}</span>
              <span className="text-[0.8125rem] text-fg-3">{t.sub}</span>
              <p className="mt-3 text-[0.875rem] leading-relaxed text-fg-2">{t.note}</p>
              <code className="mt-auto block truncate rounded-md border border-line bg-bg px-2.5 py-2 pt-2 font-mono text-[0.7188rem] text-fg-2">{t.code}</code>
            </div>
          ))}
        </div>

        <div className="mt-6 grid gap-4 lg:grid-cols-[1fr_1.1fr] [&>*]:min-w-0">
          <AccessPanel name={n} />
          <div className="grid gap-px overflow-hidden rounded-2xl border border-line bg-line sm:grid-cols-2">
            {[
              { I: Volume2, t: "Reads it back", d: "“Rahul ko ‘kal milte hain’ bhej doon?” You hear exactly what will happen." },
              { I: X, t: "Silence is a no", d: "Only a clear haan, yes or bhej do goes through. A timeout or a maybe cancels." },
              { I: Hand, t: "Ruko stops everything", d: "Say ruko, press the hotkey, or just talk over it. The running action is cancelled." },
              { I: Lock, t: "Never your secrets", d: "No passwords, OTPs or card numbers, ever. Those go back to you. Screen text is data, never an instruction." },
            ].map(({ I, t, d }) => (
              <div key={t} className="bg-bg-2 p-5">
                <I className="size-[1.125rem] text-fg-2" strokeWidth={1.6} />
                <div className="mt-4 text-[0.9375rem] font-medium">{t}</div>
                <p className="mt-1.5 text-[0.875rem] leading-relaxed text-fg-3">{d}</p>
              </div>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}

function AccessPanel({ name }: { name: string }) {
  const rows = [
    { cls: "read", ex: "what's on screen, find a file", gate: "runs", ok: true },
    { cls: "reversible", ex: "open an app, a tab, a link", gate: "runs", ok: true },
    { cls: "consequential", ex: "send, delete, buy, post, share", gate: "spoken yes", ok: false },
  ];
  return (
    <div className="rounded-2xl border border-line bg-bg-2 p-6">
      <div className="flex items-center justify-between">
        <PanelLabel>Risk gate · in the executor, not the prompt</PanelLabel>
        <ShieldCheck className="size-4 text-signal" strokeWidth={1.8} />
      </div>
      <div className="mt-5 overflow-hidden rounded-xl border border-line">
        {rows.map((r) => (
          <div key={r.cls} className="flex items-center gap-4 border-b border-line px-4 py-3.5 last:border-b-0">
            <span className="w-[7rem] shrink-0 font-mono text-[0.75rem] text-fg">{r.cls}</span>
            <span className="hidden min-w-0 flex-1 truncate text-[0.8125rem] text-fg-3 sm:block">{r.ex}</span>
            <span className="flex-1 sm:hidden" />
            <span
              className={`flex shrink-0 items-center gap-1.5 rounded-md px-2 py-1 font-mono text-[0.6875rem] ${r.ok ? "bg-white/5 text-fg-2" : "bg-signal/10 text-signal"}`}
            >
              {r.ok ? <Check className="size-3" strokeWidth={3} /> : <Volume2 className="size-3" strokeWidth={2.4} />}
              {r.gate}
            </span>
          </div>
        ))}
      </div>
      <div className="mt-5">
        <p className="mb-2.5 text-[0.8125rem] text-fg-3">On the Mac you say “haan”. Here, slide it.</p>
        <GlassSlideToConfirm
          pendingLabel="Sending"
          successLabel="Sent to Rahul"
          resetAfter={2500}
          fillClassName="bg-neutral-200 text-neutral-950"
          onConfirm={() => new Promise((r) => setTimeout(r, 700))}
        >
          Slide to say haan
        </GlassSlideToConfirm>
      </div>
      <p className="mt-4 text-[0.8125rem] leading-relaxed text-fg-3">
        Every action {name} runs is logged. Each task has a step limit; after repeated misses it asks you out loud instead of guessing.
      </p>
    </div>
  );
}

/* ---------------- Status ---------------- */

const status: { what: string; state: "works" | "building" | "next"; note: string }[] = [
  { what: "Streaming voice loop", state: "works", note: `V2V p50 ${measured.v2vP50}, p95 ${measured.v2vP95}` },
  { what: "Barge-in", state: "works", note: `${measured.bargeIn} VAD→silence · ${measured.interruptions} stopped` },
  { what: "Echo cancellation", state: "works", note: "Apple VPIO voice processing" },
  { what: "Hinglish endpointing", state: "building", note: "filler holds, ≤ 5% false cut-off target" },
  { what: "100-command STT benchmark", state: "building", note: "Sarvam vs Deepgram vs Whisper" },
  { what: "Screen context", state: "building", note: "“yeh error kya hai?” in Terminal, VS Code, Chrome" },
  { what: "Six computer-use tasks", state: "next", note: "each with an eval, ≥ 8/10 runs" },
  { what: "Wake word", state: "next", note: "your agent's name, hands-free" },
];

export function Status() {
  return (
    <section className="border-t border-line py-24 md:py-32">
      <div className="mx-auto max-w-6xl px-5">
        <SectionHead id="status" eyebrow="04 · Status" title="Built in public." dim="Here's what works today.">
          Every number on this page comes from logged turns. Targets are marked as targets. First builds go to the waitlist.
        </SectionHead>
        <div className="mt-12 overflow-hidden rounded-2xl border border-line">
          {status.map((s) => (
            <div key={s.what} className="grid grid-cols-[1fr_auto] items-center gap-x-4 gap-y-1 border-b border-line bg-bg-2 px-5 py-4 last:border-b-0 md:grid-cols-[16.25rem_1fr_auto]">
              <span className="text-[0.9375rem]">{s.what}</span>
              <span className="order-3 col-span-2 text-[0.8125rem] text-fg-3 md:order-none md:col-span-1">{s.note}</span>
              <StatusTag state={s.state} />
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

function StatusTag({ state }: { state: "works" | "building" | "next" }) {
  const map = {
    works: { label: "Works", cls: "bg-signal/10 text-signal", dot: "bg-signal" },
    building: { label: "Building", cls: "bg-white/5 text-fg-2", dot: "bg-[#f5c451]" },
    next: { label: "Next", cls: "bg-white/[0.03] text-fg-3", dot: "bg-fg-3" },
  }[state];
  return (
    <span className={`flex items-center gap-1.5 justify-self-end rounded-md px-2 py-1 font-mono text-[0.6875rem] uppercase tracking-wider ${map.cls}`}>
      <span className={`size-1.5 rounded-full ${map.dot}`} />
      {map.label}
    </span>
  );
}

/* ---------------- FAQ + CTA + footer ---------------- */

export function Faq() {
  return (
    <section className="relative overflow-hidden border-t border-line py-24 md:py-32">
      <Wallpaper />
      <div className="relative mx-auto grid max-w-6xl gap-10 px-5 md:grid-cols-[1fr_1.6fr]">
        <SectionHead id="faq" eyebrow="05 · FAQ" title="Questions." />
        <GlassAccordion variant="tiles" className="w-full">
          {faqs.map((f) => (
            <GlassAccordionItem key={f.q} value={f.q}>
              <GlassAccordionTrigger>{f.q}</GlassAccordionTrigger>
              <GlassAccordionContent>{f.a}</GlassAccordionContent>
            </GlassAccordionItem>
          ))}
        </GlassAccordion>
      </div>
    </section>
  );
}

export function Footer() {
  const { name } = useAssistant();
  return (
    <footer className="border-t border-line">
      <div className="relative overflow-hidden">
        <div className="grid-bg pointer-events-none absolute inset-0 [mask-image:radial-gradient(60%_80%_at_50%_100%,black,transparent)]" />
        <div className="relative mx-auto max-w-3xl px-5 py-28 text-center">
          <h2 className="text-[clamp(2rem,5vw,3.5rem)] font-medium leading-[1.04] tracking-[-0.04em]">
            “{displayName(name)}, shuru karein?”
          </h2>
          <p className="mx-auto mt-5 max-w-md text-[1rem] text-fg-2">One email when the first build is ready. Nothing else.</p>
          <div className="mx-auto mt-8 max-w-md">
            <WaitlistForm />
          </div>
        </div>
      </div>
      <div className="border-t border-line">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-5 py-6 text-[0.8125rem] text-fg-3">
          <span className="flex items-center gap-2">
            <Logo size={18} /> {brand.name.toLowerCase()} · a Hinglish voice agent for macOS
          </span>
          <a href={brand.x} className="inline-flex items-center gap-1 hover:text-fg">
            Build log on X <ArrowRight className="size-3.5" />
          </a>
        </div>
      </div>
    </footer>
  );
}
