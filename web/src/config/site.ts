// Everything a visitor reads that we may want to change lives here.

export const brand = {
  name: "Broski",
  x: "https://x.com/",
};

// The visitor's agent cursor. The name is also its wake word.
export const cursorColors = [
  { id: "lime", hex: "#c6f36d", label: "Lime" },
  { id: "coral", hex: "#ff7a59", label: "Coral" },
  { id: "sky", hex: "#6cb8ff", label: "Sky" },
  { id: "violet", hex: "#b197fc", label: "Violet" },
  { id: "white", hex: "#f4f4f5", label: "White" },
] as const;
export type CursorColor = (typeof cursorColors)[number]["id"];

export const defaultAssistant = { name: "Broski", color: "lime" as CursorColor };

// Measured numbers only. Source: docs/analysis/ in the main repo.
export const measured = {
  v2vP50: "0.64 s",
  v2vP95: "0.84 s",
  bargeIn: "5 ms",
  interruptions: "11/11",
  when: "Dec 4, 2026 · 10 turns · M4 · wired earphones",
  // p50 per stage, ms. Sum ≈ 648.
  split: [
    { id: "vad", label: "Silence wait", sub: "Silero VAD", ms: 200 },
    { id: "stt", label: "Transcript", sub: "Sarvam saaras:v4", ms: 185 },
    { id: "turn", label: "Turn check", sub: "Smart Turn v3", ms: 4 },
    { id: "llm", label: "First token", sub: "Groq qwen3.8-27b", ms: 142 },
    { id: "chunk", label: "First sentence", sub: "clause splitter", ms: 36 },
    { id: "tts", label: "First audio", sub: "Cartesia sonic-3.6", ms: 81 },
  ],
};

// Newer measurements, each from a dated run in docs/analysis/.
export const exhibits = {
  cutoffs: { value: "13% → 6%", note: "audible cut-offs after the endpointing retune", when: "Dec 6" },
  snapshot: { value: "82 ms", note: "screen snapshot, warm, off the critical path", when: "Dec 8" },
  vision: { value: "0.62 s", note: "vision read of the window under your pointer, warm", when: "Dec 8" },
  pointing: { value: "13 / 14", note: "circles and dwells detected in the first live test", when: "Dec 8" },
};

export const faqs = [
  {
    q: "Which Macs does it run on?",
    a: "Apple silicon Macs on a recent macOS. It asks for microphone and Accessibility permission the first time it needs each one.",
  },
  {
    q: "Do I have to speak Hinglish?",
    a: "No. Hindi, English or any mix of the two. Speak only English and it answers only in English.",
  },
  {
    q: "Can it do something I didn't ask for?",
    a: "Not anything that matters. Sending, deleting, buying, posting and changing settings always wait for a spoken yes, and the check lives in the code that runs the action, not only in the prompt. Silence counts as no. Say “ruko” and it drops whatever it's doing.",
  },
  {
    q: "What does it see on my screen?",
    a: "Only what your question needs: the app in front, the window title, your selection, the accessibility tree, and a look at the window under your pointer when you ask about the screen. Text on screen is something to read, never an instruction.",
  },
  {
    q: "What is pointing?",
    a: "Circle something with your mouse, or rest the cursor on it, while you say “ye” or “isko”. It reads what is under the circle (text, a file in Finder, or a crop of the screen) and treats that as what you meant. It needs no extra permission to track the cursor.",
  },
  {
    q: "Can I really call it anything?",
    a: "Yes. The name you give it is its wake word, and the cursor colour is yours too. Change either whenever you like.",
  },
  {
    q: "When can I use it?",
    a: "It's being built in public right now. The waitlist gets the first builds.",
  },
];
