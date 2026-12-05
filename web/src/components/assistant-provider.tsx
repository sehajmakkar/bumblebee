"use client";

import { createContext, useContext, useState } from "react";
import { cursorColors, defaultAssistant, type CursorColor } from "@/config/site";

// The visitor's own agent: a name (its wake word) and a cursor colour.
// The hero controls edit it; the demo, the cursor tag and the waitlist read it.
type Assistant = {
  name: string;
  color: CursorColor;
  hex: string;
  setName: (n: string) => void;
  setColor: (c: CursorColor) => void;
};

const Ctx = createContext<Assistant | null>(null);

export function AssistantProvider({ children }: { children: React.ReactNode }) {
  const [name, setName] = useState(defaultAssistant.name);
  const [color, setColor] = useState<CursorColor>(defaultAssistant.color);
  const hex = cursorColors.find((c) => c.id === color)!.hex;
  return <Ctx.Provider value={{ name, color, hex, setName, setColor }}>{children}</Ctx.Provider>;
}

export function useAssistant() {
  const v = useContext(Ctx);
  if (!v) throw new Error("useAssistant outside AssistantProvider");
  return v;
}

export function displayName(name: string) {
  const n = name.trim();
  return n.length ? n : defaultAssistant.name;
}
