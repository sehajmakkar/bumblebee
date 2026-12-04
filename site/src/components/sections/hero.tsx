"use client";

import { AnimatePresence, motion } from "motion/react";
import { useEffect, useMemo, useRef, useState, type ComponentType, type SVGProps } from "react";
import { nameIdeas } from "@/config/site";
import RotatingText, { type RotatingTextRef } from "../reactbits/RotatingText";
import { useAssistant } from "../assistant-context";
import { Mascot } from "../mascot";
import { WaitlistForm } from "../waitlist-form";
import {
  IconBell,
  IconCalendar,
  IconChat,
  IconCode,
  IconGlobe,
  IconGrid,
  IconMail,
  IconMusic,
  IconTag,
  IconTerminal,
} from "../icons";

type Icon = ComponentType<SVGProps<SVGSVGElement>>;

const languages: { text: string; Icon: Icon }[] = [
  { text: "Hinglish", Icon: IconChat },
  { text: "English", Icon: IconGlobe },
  { text: "हिंदी", Icon: IconChat },
];

const actions: { text: string; Icon: Icon }[] = [
  { text: "fixes the error", Icon: IconTerminal },
  { text: "writes the email", Icon: IconMail },
  { text: "sets the reminder", Icon: IconBell },
  { text: "opens the app", Icon: IconGrid },
  { text: "plays the song", Icon: IconMusic },
];

// Apps it will drive, as plain glyph tiles (no real logos). The middle one is the visitor's.
const tiles: { Icon: Icon; bg: string; fg: string; r: number }[] = [
  { Icon: IconCalendar, bg: "#ffffff", fg: "#e2483d", r: -8 },
  { Icon: IconCode, bg: "#1d6ff2", fg: "#ffffff", r: 5 },
  { Icon: IconTerminal, bg: "#141311", fg: "#9ef08a", r: -4 },
  { Icon: IconMail, bg: "#ffffff", fg: "#1d6ff2", r: 4 },
  { Icon: IconGlobe, bg: "#f15a29", fg: "#ffffff", r: -5 },
  { Icon: IconMusic, bg: "#fc3c5f", fg: "#ffffff", r: 7 },
];

function Slot({
  onTap,
  Icon,
  iconKey,
  iconNode,
  children,
  label,
}: {
  onTap: () => void;
  Icon?: Icon;
  iconKey?: string | number;
  iconNode?: React.ReactNode;
  children: React.ReactNode;
  label: string;
}) {
  return (
    <motion.button
      type="button"
      layout
      onClick={onTap}
      aria-label={label}
      whileTap={{ scale: 0.96, rotate: -1 }}
      transition={{ type: "spring", stiffness: 420, damping: 30 }}
      className="marker group mx-[0.08em] inline-flex cursor-pointer items-center gap-[0.18em] align-baseline text-ink"
    >
      <motion.span layout className="inline-grid size-[0.82em] place-items-center rounded-[0.2em] bg-ink text-honey shadow-[0_2px_0_rgba(0,0,0,.25)]">
        {iconNode ??
          (Icon ? (
            <AnimatePresence mode="popLayout" initial={false}>
              <motion.span
                key={iconKey}
                initial={{ scale: 0.3, rotate: -40, opacity: 0 }}
                animate={{ scale: 1, rotate: 0, opacity: 1 }}
                exit={{ scale: 0.3, rotate: 40, opacity: 0 }}
                className="grid place-items-center"
              >
                <Icon className="size-[0.5em]" strokeWidth={2.4} />
              </motion.span>
            </AnimatePresence>
          ) : null)}
      </motion.span>
      {children}
    </motion.button>
  );
}

export function Hero() {
  const { display, setName, mascot } = useAssistant();
  const nameRef = useRef<RotatingTextRef>(null);
  const langRef = useRef<RotatingTextRef>(null);
  const actRef = useRef<RotatingTextRef>(null);
  const [lang, setLang] = useState(0);
  const [act, setAct] = useState(0);
  const [taps, setTaps] = useState(0);
  const [custom, setCustom] = useState<string | null>(null);

  // Remember the last name they typed themselves so tapping through ideas can come back to it.
  useEffect(() => {
    if (!nameIdeas.includes(display)) setCustom(display);
  }, [display]);

  const names = useMemo(() => (custom && !nameIdeas.includes(custom) ? [...nameIdeas, custom] : nameIdeas), [custom]);

  useEffect(() => {
    const i = names.indexOf(display);
    if (i >= 0) nameRef.current?.jumpTo(i);
  }, [display, names]);

  const tap = (fn: () => void) => () => {
    fn();
    setTaps((t) => t + 1);
  };

  const ActIcon = actions[act].Icon;
  const LangIcon = languages[lang].Icon;
  const hint = taps === 0 ? "Tap a highlighted word to change it." : taps < 4 ? "Every name works as the wake word." : "Pick yours further down.";

  return (
    <section id="top" className="relative overflow-hidden px-5 pb-24 pt-14 sm:pt-20">
      {/* app tiles + the visitor's own */}
      <div className="relative mx-auto flex max-w-3xl items-end justify-center gap-2.5 sm:gap-4">
        {tiles.slice(0, 3).map((t, i) => (
          <Tile key={i} {...t} delay={0.05 * i} />
        ))}
        <motion.div
          initial={{ y: 24, opacity: 0, scale: 0.8 }}
          animate={{ y: 0, opacity: 1, scale: 1 }}
          transition={{ type: "spring", stiffness: 300, damping: 18, delay: 0.25 }}
          className="relative -mb-1 grid size-[76px] place-items-center rounded-[22px] bg-paper shadow-[0_10px_30px_-10px_rgba(20,19,17,.45)] ring-[3px] ring-ink sm:size-[92px]"
        >
          <Mascot id={mascot} size={70} blink />
          <span className="pointer-events-none absolute -top-12 left-1/2 -translate-x-[110%] whitespace-nowrap font-serif text-[22px] italic text-ink">
            yours
          </span>
          <svg className="pointer-events-none absolute -top-10 left-1/2 -translate-x-[10%] text-[#2b5cff]" width="44" height="34" viewBox="0 0 44 34" fill="none" aria-hidden>
            <path d="M3 6 C 18 0, 32 6, 36 24" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" />
            <path d="M29 20 L36 26 L40 17" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
        </motion.div>
        {tiles.slice(3).map((t, i) => (
          <Tile key={i + 3} {...t} delay={0.15 + 0.05 * i} />
        ))}
      </div>

      {/* the swap headline */}
      <h1 className="mx-auto mt-14 max-w-5xl text-center font-display text-[clamp(38px,6.6vw,92px)] font-extrabold leading-[1.06] tracking-[-0.045em]">
        <span className="block">
          Say{" "}
          <Slot
            label={`Assistant name: ${display}. Tap to try another name.`}
            onTap={tap(() => nameRef.current?.next())}
            iconNode={<Mascot id={mascot} size={26} instant className="size-[0.62em]" />}
          >
            <RotatingText
              ref={nameRef}
              texts={names}
              auto={false}
              effect="drop"
              staggerDuration={0.025}
              onNext={(i) => setName(names[i])}
              mainClassName="inline-flex"
            />
          </Slot>
          ,
        </span>
        <span className="block text-muted">
          talk in{" "}
          <Slot label={`Language: ${languages[lang].text}. Tap to change.`} onTap={tap(() => langRef.current?.next())} Icon={LangIcon} iconKey={lang}>
            <RotatingText ref={langRef} texts={languages.map((l) => l.text)} auto={false} effect="flip" staggerDuration={0.02} onNext={setLang} mainClassName="inline-flex" />
          </Slot>
          ,
        </span>
        <span className="block text-muted">
          and it{" "}
          <Slot label={`Action: ${actions[act].text}. Tap to change.`} onTap={tap(() => actRef.current?.next())} Icon={ActIcon} iconKey={act}>
            <RotatingText ref={actRef} texts={actions.map((a) => a.text)} auto={false} effect="slide" staggerDuration={0.012} onNext={setAct} mainClassName="inline-flex" />
          </Slot>
          .
        </span>
      </h1>

      <div className="mt-5 flex items-center justify-center gap-2 text-[14px] text-ink/60">
        <AnimatePresence mode="wait">
          <motion.span key={hint} initial={{ opacity: 0, y: 4 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -4 }}>
            {hint}
          </motion.span>
        </AnimatePresence>
        <svg width="22" height="16" viewBox="0 0 22 16" className="text-[#2b5cff]" aria-hidden>
          <path d="M2 14 C 8 14, 14 10, 18 3 M13 4 L18 2 L19 7" stroke="currentColor" strokeWidth="1.8" fill="none" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </div>

      <p className="mx-auto mt-10 max-w-[620px] text-center text-[18px] leading-[1.65] text-ink/70">
        A voice assistant for your Mac that you name yourself. Talk the way you actually talk, Hindi and English in the same sentence. It answers in{" "}
        <b className="font-semibold text-ink">under a second</b>, stops the moment you say <i className="font-serif text-[1.15em] text-ink">“ruko”</i>, and
        does the clicking for you, after asking out loud first.
      </p>

      <div className="mt-9 flex flex-col items-center gap-3">
        <WaitlistForm id="hero-form" />
        <p className="flex items-center gap-1.5 text-[13px] text-ink/60">
          <IconTag className="size-4 text-honey-deep" />
          Mac with Apple silicon. Early builds go out in waves from December 2026.
        </p>
      </div>
    </section>
  );
}

function Tile({ Icon, bg, fg, r, delay }: { Icon: Icon; bg: string; fg: string; r: number; delay: number }) {
  return (
    <motion.div
      initial={{ y: 30, opacity: 0, rotate: 0 }}
      animate={{ y: 0, opacity: 1, rotate: r }}
      whileHover={{ y: -6, rotate: 0 }}
      transition={{ type: "spring", stiffness: 260, damping: 16, delay }}
      className="hidden size-[52px] place-items-center rounded-[16px] shadow-[0_8px_20px_-8px_rgba(20,19,17,.35)] ring-1 ring-ink/10 min-[420px]:grid sm:size-[62px]"
      style={{ background: bg, color: fg }}
    >
      <Icon className="size-7" />
    </motion.div>
  );
}
