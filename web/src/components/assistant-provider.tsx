"use client";

import { createContext, useContext, useState } from "react";
import { defaultAssistant, type MascotId, type VoiceId } from "@/config/site";

// The visitor's own assistant. "Make it yours" edits it; the hero demo,
// nav mark and waitlist success message all read it.
type Assistant = {
  name: string;
  mascot: MascotId;
  voice: VoiceId;
  setName: (n: string) => void;
  setMascot: (m: MascotId) => void;
  setVoice: (v: VoiceId) => void;
};

const Ctx = createContext<Assistant | null>(null);

export function AssistantProvider({ children }: { children: React.ReactNode }) {
  const [name, setName] = useState(defaultAssistant.name);
  const [mascot, setMascot] = useState<MascotId>(defaultAssistant.mascot);
  const [voice, setVoice] = useState<VoiceId>(defaultAssistant.voice);
  return (
    <Ctx.Provider value={{ name, mascot, voice, setName, setMascot, setVoice }}>
      {children}
    </Ctx.Provider>
  );
}

export function useAssistant() {
  const v = useContext(Ctx);
  if (!v) throw new Error("useAssistant outside AssistantProvider");
  return v;
}

/** The name as it should be spoken: trimmed, falling back to the default. */
export function displayName(name: string) {
  const n = name.trim();
  return n.length ? n : defaultAssistant.name;
}
