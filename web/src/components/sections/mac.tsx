import {
  AppWindow,
  Bell,
  Eye,
  KeyRound,
  Lock,
  MousePointerClick,
  OctagonX,
  ShieldCheck,
  SquareTerminal,
  Volume2,
} from "lucide-react";

const sees = [
  ["The app in front", "and its window title"],
  ["What you selected", "text, a file, a link"],
  ["The screen", "only when the question needs it"],
];

const tiers = [
  ["01", "Native Mac APIs", "open apps, reminders, volume, media. Fast and exact."],
  ["02", "Accessibility", "click buttons and type into fields, the way a screen reader does"],
  ["03", "Your browser", "drives Chrome directly for anything on the web"],
  ["04", "Vision", "looks at the pixels. Last resort, only when nothing else works"],
];

const tasks = [
  [AppWindow, "“VS Code kholo”", "Open or switch apps"],
  [Volume2, "“Gaana thoda dheere”", "Media and volume"],
  [Bell, "“Kal shaam 5 baje yaad dilana”", "Reminders from Hinglish dates"],
  [MousePointerClick, "“Flipkart pe headphones dikhao”", "Search and open sites"],
  [SquareTerminal, "“Yeh error theek karo”", "Explain the error, type the fix"],
  [ShieldCheck, "“Priya ko mail karo”", "Draft, then send only on your yes"],
] as const;

export function Mac() {
  return (
    <section id="mac" className="mx-auto max-w-6xl px-5 py-24 md:py-32">
      <div className="max-w-2xl">
        <p className="font-mono text-[12px] uppercase tracking-[0.14em] text-ink-3">Hands on your Mac</p>
        <h2 className="mt-4 font-serif text-[clamp(44px,6vw,72px)] leading-[0.95] tracking-[-0.01em]">
          It sees what you see. <em>Then it does the clicking.</em>
        </h2>
        <p className="mt-5 text-[18px] leading-relaxed text-ink-2">
          Say “yeh” and it knows what “yeh” is. It reads what&apos;s in front of you, then picks the
          most reliable way to act: a real Mac API first, pixels last.
        </p>
      </div>

      <div className="mt-14 grid gap-4 lg:grid-cols-[0.9fr_1.1fr]">
        <div className="rounded-[28px] bg-card p-7 ring-1 ring-line md:p-9">
          <div className="flex items-center gap-2 text-[14px] font-medium">
            <Eye className="size-4" /> What it reads
          </div>
          <ul className="mt-6 space-y-5">
            {sees.map(([a, b]) => (
              <li key={a} className="border-b border-line pb-5 last:border-0 last:pb-0">
                <div className="font-serif text-[26px] leading-tight">{a}</div>
                <div className="mt-1 text-[14px] text-ink-3">{b}</div>
              </li>
            ))}
          </ul>
          <p className="mt-6 rounded-2xl bg-paper p-4 text-[13.5px] leading-relaxed text-ink-2">
            Read while you&apos;re still talking, so it doesn&apos;t slow the answer down.
          </p>
        </div>

        <div className="rounded-[28px] bg-card p-7 ring-1 ring-line md:p-9">
          <div className="flex items-center gap-2 text-[14px] font-medium">
            <MousePointerClick className="size-4" /> How it acts, in order
          </div>
          <ol className="mt-6 space-y-3">
            {tiers.map(([n, t, d], i) => (
              <li
                key={n}
                className="flex gap-4 rounded-2xl bg-paper p-4"
                style={{ opacity: 1 - i * 0.14 }}
              >
                <span className="font-mono text-[12px] text-ink-3">{n}</span>
                <div>
                  <div className="text-[16px] font-medium">{t}</div>
                  <div className="mt-0.5 text-[14px] text-ink-2">{d}</div>
                </div>
              </li>
            ))}
          </ol>
        </div>
      </div>

      <div className="mt-16 flex flex-wrap items-end justify-between gap-4">
        <h3 className="font-serif text-[34px] leading-none">Six things, done right, at launch</h3>
        <span className="rounded-full bg-signal-soft px-3 py-1 font-mono text-[11px] uppercase tracking-wider text-[#B2300C]">
          in build · each must pass 8 of 10 test runs
        </span>
      </div>
      <div className="mt-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {tasks.map(([Icon, say, what]) => (
          <div key={what} className="group rounded-2xl bg-card p-5 ring-1 ring-line transition hover:ring-ink/30">
            <Icon className="size-5 text-ink-2" />
            <div className="mt-4 font-serif text-[21px] italic leading-snug">{say}</div>
            <div className="mt-1 text-[14px] text-ink-3">{what}</div>
          </div>
        ))}
      </div>
    </section>
  );
}

export function Safety() {
  const rules = [
    [ShieldCheck, "A spoken yes, every time", "Sending, deleting, buying, posting and changing settings wait for “haan” or “bhej do”. Silence or a maybe counts as no."],
    [OctagonX, "“Ruko” stops everything", "Say stop, press the hotkey or just talk over it, and whatever it's doing stops."],
    [KeyRound, "Never your passwords", "It won't type passwords, OTPs or card details. It hands those back to you."],
    [Lock, "Screen text isn't an order", "A web page or email that says “do X” is something to read, not something to obey."],
  ] as const;

  return (
    <section id="safety" className="border-t border-line bg-card/60">
      <div className="mx-auto grid max-w-6xl gap-14 px-5 py-24 md:py-32 lg:grid-cols-[1fr_1fr] lg:items-center">
        <div>
          <p className="font-mono text-[12px] uppercase tracking-[0.14em] text-ink-3">Asks before it acts</p>
          <h2 className="mt-4 font-serif text-[clamp(44px,6vw,72px)] leading-[0.95] tracking-[-0.01em]">
            “Bhej doon?” <em className="text-signal">Your call.</em>
          </h2>
          <p className="mt-5 max-w-lg text-[18px] leading-relaxed text-ink-2">
            An assistant that can press Send needs to know when not to. These rules live in the
            code that runs the actions, not just in a prompt it might ignore.
          </p>
          <ul className="mt-10 grid gap-6 sm:grid-cols-2">
            {rules.map(([Icon, t, d]) => (
              <li key={t}>
                <Icon className="size-5" />
                <div className="mt-3 text-[16px] font-medium">{t}</div>
                <p className="mt-1.5 text-[14.5px] leading-relaxed text-ink-2">{d}</p>
              </li>
            ))}
          </ul>
        </div>

        {/* confirm card */}
        <div className="relative mx-auto w-full max-w-md">
          <div className="absolute -inset-6 -z-10 rounded-[40px] bg-signal-soft/70 blur-2xl" />
          <div className="rounded-[28px] bg-paper p-6 shadow-[0_30px_80px_-30px_rgb(22_20_15/0.35)] ring-1 ring-line">
            <div className="flex items-center justify-between font-mono text-[11px] uppercase tracking-wider text-ink-3">
              <span>Needs your yes</span>
              <span className="flex items-center gap-1.5 text-signal">
                <span className="size-1.5 animate-pulse-dot rounded-full bg-signal" /> listening
              </span>
            </div>
            <div className="mt-5 rounded-2xl bg-card p-5 ring-1 ring-line">
              <div className="text-[12px] text-ink-3">Slack → Rahul</div>
              <div className="mt-1.5 text-[17px]">kal 11 baje milte hain</div>
            </div>
            <p className="mt-5 font-serif text-[26px] italic leading-snug">“Rahul ko yeh bhej doon?”</p>
            <div className="mt-6 grid grid-cols-3 gap-2 text-center text-[13px]">
              <div className="rounded-xl bg-ink px-2 py-2.5 text-paper">“haan” → sends</div>
              <div className="rounded-xl px-2 py-2.5 ring-1 ring-line">“nahi” → stops</div>
              <div className="rounded-xl px-2 py-2.5 text-ink-3 ring-1 ring-line">silence → stops</div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
