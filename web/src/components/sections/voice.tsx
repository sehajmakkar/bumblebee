import { metrics } from "@/config/site";

// p50 per stage, Dec 4 00:36 live run (docs/analysis/2026-12-04-cartesia-live.md).
const split = [
  { k: "You stop talking, it waits to be sure", ms: 200, c: "bg-white/25" },
  { k: "Speech → text", ms: 185, c: "bg-white/45" },
  { k: "Thinks of the first words", ms: 142, c: "bg-signal" },
  { k: "First sentence ready", ms: 36, c: "bg-signal/60" },
  { k: "Text → voice", ms: 81, c: "bg-white/70" },
];
const total = split.reduce((a, s) => a + s.ms, 0);

export function Voice() {
  return (
    <section id="voice" className="bg-night text-paper">
      <div className="mx-auto max-w-6xl px-5 py-24 md:py-32">
        <div className="max-w-2xl">
          <p className="font-mono text-[12px] uppercase tracking-[0.14em] text-white/45">
            Voice that keeps up
          </p>
          <h2 className="mt-4 font-serif text-[clamp(44px,6vw,72px)] leading-[0.95] tracking-[-0.01em]">
            Talks like a person. <em className="text-signal">Waits like one too.</em>
          </h2>
          <p className="mt-5 text-[18px] leading-relaxed text-white/65">
            Most voice assistants either cut you off at the first pause or make you wait. This one
            is tuned for how Hinglish is actually spoken: the “matlab…”, the “woh…”, the switch
            from Hindi to English halfway through a sentence.
          </p>
        </div>

        <div className="mt-14 grid gap-4 md:grid-cols-3">
          {Object.values(metrics).map((m, i) => (
            <div key={m.label} className="flex flex-col rounded-[24px] bg-night-2 p-7 ring-1 ring-white/10">
              <div className="flex items-baseline gap-1.5">
                <span className="font-serif text-[76px] leading-none">{m.value}</span>
                <span className="font-mono text-[18px] text-white/60">{m.unit}</span>
              </div>
              <div className="mt-2 text-[17px]">{m.label}</div>
              <p className="mt-auto pt-6 text-[13px] leading-relaxed text-white/45">
                {i === 2 && (
                  <span className="mr-2 rounded-full bg-signal/15 px-2 py-0.5 font-mono text-[10.5px] uppercase tracking-wider text-signal">
                    in build
                  </span>
                )}
                {m.how}
              </p>
            </div>
          ))}
        </div>

        {/* where the time goes */}
        <div className="mt-4 rounded-[24px] bg-night-2 p-7 ring-1 ring-white/10 md:p-9">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <h3 className="text-[17px]">Where one answer&apos;s time goes</h3>
            <span className="font-mono text-[12px] text-white/45">
              median per stage, live run, Dec 4 · {total} ms total
            </span>
          </div>
          <div className="mt-6 flex h-12 overflow-hidden rounded-xl" role="img" aria-label={`Timeline of ${total} milliseconds split across five stages`}>
            {split.map((s) => (
              <div key={s.k} className={`${s.c} border-r-2 border-night-2 last:border-0`} style={{ width: `${(s.ms / total) * 100}%` }} />
            ))}
          </div>
          <ul className="mt-5 grid gap-x-6 gap-y-3 sm:grid-cols-2 lg:grid-cols-5">
            {split.map((s) => (
              <li key={s.k} className="flex gap-2.5">
                <span className={`mt-1.5 size-2.5 shrink-0 rounded-sm ${s.c}`} />
                <span>
                  <span className="block font-mono text-[14px]">{s.ms} ms</span>
                  <span className="block text-[13px] leading-snug text-white/50">{s.k}</span>
                </span>
              </li>
            ))}
          </ul>
          <p className="mt-6 border-t border-white/10 pt-5 text-[13px] leading-relaxed text-white/45">
            Every turn is timed from the real end of your sentence, including the silence it waits
            for. No number on this page leaves that wait out.
          </p>
        </div>
      </div>
    </section>
  );
}
