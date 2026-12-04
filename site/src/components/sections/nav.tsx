"use client";

import { AnimatePresence, motion } from "motion/react";
import { links } from "@/config/site";
import { useAssistant } from "../assistant-context";
import { Mascot } from "../mascot";

const items = [
  { href: "#turn", label: "How it feels" },
  { href: "#yours", label: "Make it yours" },
  { href: "#does", label: "What it does" },
  { href: "#rules", label: "Rules" },
];

export function Nav() {
  const { display, mascot } = useAssistant();
  return (
    <header className="sticky top-0 z-50 border-b border-transparent bg-paper/75 backdrop-blur-md">
      <nav className="mx-auto flex h-16 max-w-6xl items-center justify-between px-5">
        <a href="#top" className="flex items-center gap-2" aria-label={`${display} home`}>
          <Mascot id={mascot} size={30} instant />
          <span className="relative font-display text-[17px] font-extrabold tracking-tight">
            <AnimatePresence mode="popLayout" initial={false}>
              <motion.span
                key={display}
                initial={{ y: 10, opacity: 0 }}
                animate={{ y: 0, opacity: 1 }}
                exit={{ y: -10, opacity: 0 }}
                className="inline-block"
              >
                {display}
              </motion.span>
            </AnimatePresence>
          </span>
        </a>
        <div className="hidden items-center gap-7 text-[14px] text-ink/70 md:flex">
          {items.map((i) => (
            <a key={i.href} href={i.href} className="transition hover:text-ink">
              {i.label}
            </a>
          ))}
        </div>
        <div className="flex items-center gap-2">
          {links.x ? (
            <a href={links.x} className="hidden rounded-full px-3 py-1.5 text-[14px] text-ink/70 transition hover:text-ink sm:block">
              Follow the build
            </a>
          ) : null}
          <a href="#join" className="rounded-full bg-ink px-4 py-2 text-[14px] font-medium text-paper transition hover:bg-ink-2">
            Join waitlist
          </a>
        </div>
      </nav>
    </header>
  );
}
