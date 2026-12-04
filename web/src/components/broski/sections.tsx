"use client";

import { Plus } from "lucide-react";
import {
  Checkmark,
  HandDrawnX,
  LightningBolt,
  SpeechBubble,
  WiredMouse,
  YellowPencil,
} from "trazo-stickers";
import { brand, faqs, partners } from "@/config/site";
import { displayName, useAssistant } from "../assistant-provider";
import { Hills, usePhoto } from "./scenery";
import { PartnerSticker } from "./stickers";
import { WaitlistForm } from "./waitlist-form";

function Heading({ kicker, children }: { kicker: string; children: React.ReactNode }) {
  return (
    <div className="mx-auto max-w-3xl text-center">
      <p className="font-hand text-[26px] text-ink-2">{kicker}</p>
      <h2 className="mt-1 font-display text-[clamp(40px,6vw,76px)] leading-[1] tracking-[-0.03em]">{children}</h2>
    </div>
  );
}

/* ---------- Pick your broski ---------- */

export function Picker() {
  const { name, setName, partner, setPartner } = useAssistant();
  const n = displayName(name);
  const p = partners.find((x) => x.id === partner)!;
  return (
    <section id="pick" className="mx-auto max-w-6xl px-5 py-24 md:py-32">
      <Heading kicker="no fixed assistant here">Pick your broski.</Heading>
      <p className="mx-auto mt-5 max-w-xl text-center text-[18px] leading-relaxed text-ink-2">
        Choose a face, give it a name. The name is its wake word, so you call it like you&apos;d
        call a friend across the room.
      </p>

      <div className="mt-14 grid gap-6 lg:grid-cols-[1.35fr_1fr]">
        <div className="grid grid-cols-3 gap-2 rounded-3xl bg-white p-3 sm:grid-cols-4" role="radiogroup" aria-label="Partner">
          {partners.map((x) => {
            const on = x.id === partner;
            return (
              <button
                key={x.id}
                type="button"
                role="radio"
                aria-checked={on}
                onClick={() => setPartner(x.id)}
                className={`group flex flex-col items-center gap-3 rounded-2xl px-2 pb-4 pt-5 transition ${
                  on ? "bg-paper ring-1 ring-line" : "hover:bg-paper/70"
                }`}
              >
                <PartnerSticker id={x.id} size={84} className="transition group-hover:-rotate-6 group-hover:scale-110" />
                <span className={`text-[14px] ${on ? "font-semibold text-ink" : "text-ink-2"}`}>{x.label}</span>
              </button>
            );
          })}
        </div>

        <div className="flex flex-col justify-between rounded-3xl bg-ink p-7 text-white md:p-9">
          <div>
            <label htmlFor="broski-name" className="font-hand text-[24px] text-white/70">
              and call it…
            </label>
            <input
              id="broski-name"
              value={name}
              maxLength={12}
              spellCheck={false}
              autoComplete="off"
              onChange={(e) => setName(e.target.value.replace(/[^\p{L}\p{N} '-]/gu, ""))}
              className="mt-2 w-full border-b border-white/25 bg-transparent pb-2 font-display text-[52px] leading-none outline-none focus:border-white"
            />
            <div className="mt-3 flex flex-wrap gap-2 text-[13px]">
              {["Broski", p.call, "Chotu", "Jarvis"].map((s) => (
                <button key={s} type="button" onClick={() => setName(s)} className="rounded-lg bg-white/10 px-2.5 py-1 text-white/80 transition hover:bg-white/20">
                  {s}
                </button>
              ))}
            </div>
          </div>
          <div className="mt-10 flex items-end gap-4">
            <PartnerSticker id={partner} size={110} className="shrink-0 animate-float" />
            <div className="rounded-2xl rounded-bl-sm bg-white px-4 py-3 text-ink">
              <div className="text-[13px] text-ink-3">You</div>
              <div className="text-[18px] font-semibold">“Oye {n}!”</div>
              <div className="mt-2 text-[13px] text-ink-3">{n}</div>
              <div className="text-[18px] font-semibold">“Haan bolo, kya karna hai?”</div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}

/* ---------- What it does ---------- */

export function Does() {
  const items = [
    { S: SpeechBubble, k: "Talk", say: "“Yeh error kya hai?”", body: "Ask anything out loud, in whatever mix of Hindi and English you already speak. Cut in whenever." },
    { S: WiredMouse, k: "Do", say: "“Chrome mein flights khol do.”", body: "Opens apps, sets reminders, runs the fix in Terminal and drafts the message. You stay in your chair." },
    { S: YellowPencil, k: "Dictate", say: "“Likho: meeting 11 baje shift.”", body: "Speak into any text box on your Mac and get clean text, in the language you spoke." },
  ];
  return (
    <section id="does" className="bg-white py-24 md:py-32">
      <div className="mx-auto max-w-6xl px-5">
        <Heading kicker="one voice, three jobs">Talk. Do. Dictate.</Heading>
        <div className="mt-14 grid gap-4 md:grid-cols-3">
          {items.map(({ S, k, say, body }, i) => (
            <div key={k} className="rounded-3xl bg-paper p-7">
              <S size={64} rotate={i % 2 ? 6 : -6} />
              <h3 className="mt-6 font-display text-[34px] leading-none">{k}</h3>
              <p className="mt-3 text-[19px] font-semibold">{say}</p>
              <p className="mt-2 text-[15.5px] leading-relaxed text-ink-2">{body}</p>
            </div>
          ))}
        </div>

        <Exchange />
      </div>
    </section>
  );
}

function Exchange() {
  const { name, partner } = useAssistant();
  const n = displayName(name);
  const lines: { you: boolean; t: string }[] = [
    { you: true, t: `${n}, Rahul ko Slack pe bol do kal milte hain.` },
    { you: false, t: "Rahul ko “kal milte hain” bhej doon?" },
    { you: true, t: "Ruko… “kal 11 baje” likho." },
    { you: false, t: "Theek hai: “kal 11 baje milte hain.” Bhej doon?" },
    { you: true, t: "Haan, bhej do." },
  ];
  return (
    <div className="mx-auto mt-6 grid max-w-6xl gap-4 md:grid-cols-[1fr_1.4fr]">
      <div className="flex flex-col justify-between rounded-3xl bg-[#ffe3ec] p-7">
        <p className="font-hand text-[26px] leading-tight text-ink-2">
          you can interrupt it, change your mind, and it still checks before it sends
        </p>
        <div className="mt-8 grid grid-cols-2 gap-3">
          <div className="rounded-2xl bg-white p-4">
            <div className="font-display text-[44px] leading-none">0.64s</div>
            <div className="mt-1 text-[13px] text-ink-2">median time to start answering</div>
          </div>
          <div className="rounded-2xl bg-white p-4">
            <div className="font-display text-[44px] leading-none">5ms</div>
            <div className="mt-1 text-[13px] text-ink-2">to go quiet once it hears you cut in</div>
          </div>
        </div>
        <p className="mt-3 text-[12px] leading-relaxed text-ink-3">
          Measured on the dev build, Dec 4: from the end of your sentence to the first sound out
          (≈0.82 s as heard), and from detecting your voice to silence (≈0.25 s from your first sound).
        </p>
      </div>
      <div className="space-y-2.5 rounded-3xl bg-paper p-6">
        {lines.map((l, i) => (
          <div key={i} className={`flex items-end gap-2 ${l.you ? "justify-end" : ""}`}>
            {!l.you && <PartnerSticker id={partner} size={40} className="shrink-0" />}
            <div className={`max-w-[80%] rounded-2xl px-4 py-2.5 text-[16px] ${l.you ? "rounded-br-sm bg-ink text-white" : "rounded-bl-sm bg-white"}`}>
              {l.t}
            </div>
          </div>
        ))}
        <div className="flex items-center gap-2 pl-12 pt-1 text-[13px] font-semibold text-[#1f7a2c]">
          <Checkmark size={26} /> Sent to Rahul on Slack · you said yes
        </div>
      </div>
    </div>
  );
}

/* ---------- Asks before it acts ---------- */

export function Safe() {
  const rules = [
    { S: Checkmark, t: "A spoken yes, every time", d: "Send, delete, buy, post, change a setting: it reads it back and waits for “haan”. Silence counts as no." },
    { S: HandDrawnX, t: "“Ruko” stops everything", d: "Say stop, hit the hotkey or just talk over it. Whatever it was doing, stops." },
    { S: LightningBolt, t: "Never your passwords", d: "No passwords, OTPs or card details. It hands those back to you." },
    { S: SpeechBubble, t: "Screen text isn't an order", d: "An email that says “do X” is something to read, not something to obey." },
  ];
  return (
    <section id="safe" className="mx-auto max-w-6xl px-5 py-24 md:py-32">
      <Heading kicker="a buddy, not a loose cannon">“Bhej doon?” Your call.</Heading>
      <div className="mt-14 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {rules.map(({ S, t, d }, i) => (
          <div key={t} className="rounded-3xl bg-white p-6">
            <S size={52} rotate={i % 2 ? 8 : -8} />
            <h3 className="mt-5 text-[18px] font-bold">{t}</h3>
            <p className="mt-2 text-[15px] leading-relaxed text-ink-2">{d}</p>
          </div>
        ))}
      </div>
    </section>
  );
}

/* ---------- FAQ ---------- */

export function Faq() {
  return (
    <section id="faq" className="mx-auto grid max-w-6xl gap-10 px-5 pb-24 md:grid-cols-[0.8fr_1.2fr] md:pb-32">
      <h2 className="font-display text-[clamp(40px,5vw,64px)] leading-[1] tracking-[-0.03em]">
        Sawaal? <span className="text-ink-3">Jawaab.</span>
      </h2>
      <div className="divide-y divide-line rounded-3xl bg-white px-6">
        {faqs.map((f) => (
          <details key={f.q} className="group py-5">
            <summary className="flex cursor-pointer list-none items-center justify-between gap-6 text-[17px] font-semibold [&::-webkit-details-marker]:hidden">
              {f.q}
              <Plus className="size-5 shrink-0 text-ink-3 transition group-open:rotate-45" />
            </summary>
            <p className="mt-3 max-w-xl text-[15.5px] leading-relaxed text-ink-2">{f.a}</p>
          </details>
        ))}
      </div>
    </section>
  );
}

/* ---------- Footer: giant wordmark behind the hills ---------- */

export function Footer() {
  const { name } = useAssistant();
  const photo = usePhoto("/bg/hills.jpg");
  const cols = [
    ["Product", ["Pick yours", "What it does", "Safety", "FAQ"]],
    ["Build log", ["Day 1: it talks", "Day 2: 4.7 s → 0.78 s", "Day 3: interrupt it", "Follow on X"]],
  ] as const;
  return (
    <footer className="relative">
      <div className="mx-auto grid max-w-6xl gap-10 px-5 pb-16 md:grid-cols-[1fr_0.8fr_0.9fr_1.7fr]">
        <div>
          <div className="font-display text-[30px] leading-none">broski</div>
          <p className="mt-3 max-w-xs text-[15px] text-ink-2">A voice buddy for your Mac, built in public.</p>
        </div>
        {cols.map(([h, links]) => (
          <div key={h}>
            <div className="text-[15px] font-semibold">{h}</div>
            <ul className="mt-3 space-y-2 text-[15px] text-ink-2">
              {links.map((l) => (
                <li key={l}>
                  <a href={l === "Follow on X" ? brand.x : "#top"} className="hover:text-ink">{l}</a>
                </li>
              ))}
            </ul>
          </div>
        ))}
        <div>
          <div className="text-[15px] font-semibold">Get early access</div>
          <p className="mt-1 text-[14px] text-ink-3">{displayName(name)} will say hi when it&apos;s ready.</p>
          <div className="mt-4">
            <WaitlistForm />
          </div>
        </div>
      </div>

      <div className="relative h-[52vw] max-h-[620px] min-h-[320px]">
        {photo ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img src="/bg/hills.jpg" alt="" className="absolute inset-0 h-full w-full object-cover" />
        ) : null}
        {photo ? (
          <Wordmark />
        ) : (
          <Hills>
            <Wordmark />
          </Hills>
        )}
      </div>
    </footer>
  );
}

function Wordmark() {
  return (
    <div
      aria-hidden
      className="absolute inset-x-0 top-[14%] select-none text-center font-display text-[25vw] leading-none tracking-[-0.06em] text-white"
      style={{ textShadow: "0 20px 60px rgb(0 60 120 / 0.25)" }}
    >
      broski
    </div>
  );
}
