"use client";

import { createContext, useContext, useState } from "react";
import { defaultAssistant, type PartnerId } from "@/config/site";

// The visitor's own broski. The picker edits it; the hero headline, the demo
// and the waitlist message all read it.
type Assistant = {
  name: string;
  partner: PartnerId;
  setName: (n: string) => void;
  setPartner: (p: PartnerId) => void;
};

const Ctx = createContext<Assistant | null>(null);

export function AssistantProvider({ children }: { children: React.ReactNode }) {
  const [name, setName] = useState(defaultAssistant.name);
  const [partner, setPartner] = useState<PartnerId>(defaultAssistant.partner);
  return <Ctx.Provider value={{ name, partner, setName, setPartner }}>{children}</Ctx.Provider>;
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
