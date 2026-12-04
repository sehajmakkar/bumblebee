"use client";

import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { DEFAULT_NAME, mascots, type MascotId } from "@/config/site";

// The visitor's assistant: what they call it and which mascot it wears.
// Every section reads this, so renaming it in one place renames it everywhere.

export type WakeMode = "name" | "hotkey" | "both";

interface Assistant {
  name: string;
  setName: (n: string) => void;
  mascot: MascotId;
  setMascot: (m: MascotId) => void;
  wake: WakeMode;
  setWake: (w: WakeMode) => void;
  /** The name to show: their typed name, or the default when it's empty. */
  display: string;
}

const Ctx = createContext<Assistant | null>(null);
const KEY = "bb-assistant";
export const MAX_NAME = 24;

export function cleanName(raw: string): string {
  return raw.replace(/[^\p{L}\p{M}\p{N} .'-]/gu, "").replace(/\s+/g, " ").slice(0, MAX_NAME);
}

export function AssistantProvider({ children }: { children: ReactNode }) {
  const [name, setNameRaw] = useState(DEFAULT_NAME);
  const [mascot, setMascot] = useState<MascotId>("bee");
  const [wake, setWake] = useState<WakeMode>("both");
  const [loaded, setLoaded] = useState(false);

  // Restore their pick after hydration (localStorage isn't there on the server).
  useEffect(() => {
    try {
      const saved = JSON.parse(localStorage.getItem(KEY) ?? "null");
      if (saved?.name) setNameRaw(cleanName(saved.name));
      if (mascots.some((m) => m.id === saved?.mascot)) setMascot(saved.mascot);
      if (["name", "hotkey", "both"].includes(saved?.wake)) setWake(saved.wake);
    } catch {}
    setLoaded(true);
  }, []);

  useEffect(() => {
    if (loaded) localStorage.setItem(KEY, JSON.stringify({ name, mascot, wake }));
  }, [name, mascot, wake, loaded]);

  const value = useMemo<Assistant>(
    () => ({
      name,
      setName: (n) => setNameRaw(cleanName(n)),
      mascot,
      setMascot,
      wake,
      setWake,
      display: name.trim() || DEFAULT_NAME,
    }),
    [name, mascot, wake],
  );

  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useAssistant(): Assistant {
  const v = useContext(Ctx);
  if (!v) throw new Error("useAssistant must be inside <AssistantProvider>");
  return v;
}
