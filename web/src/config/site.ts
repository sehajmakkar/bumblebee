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

// What it does today. Sources: docs/analysis/2026-12-09-*.md and 2026-12-10-agent-lane-evals.md.
export const actions = {
  agent: { value: "31 / 32", note: "test jobs done right, median 10.7 s each · Dec 10, on test files" },
  turn: { value: "1.29 s", note: "from your last word to “done”, median of 4 · was 2.20 s" },
  quick: [
    { say: "Notes kholo", does: "opens or quits any app", ms: "117 ms" },
    { say: "event loop ke docs dhoondo", does: "searches Google or opens a site", ms: "68 ms" },
    { say: "5 minute mein yaad dilana", does: "sets a reminder", ms: "232 ms" },
    { say: "isko delete kar do", does: "asks first, then moves it to the Trash", ms: "181 ms" },
    { say: "in PDFs ko merge karo", does: "one new PDF, originals untouched", ms: "new" },
    { say: "Delhi ka mausam kaisa hai?", does: "looks up weather and news", ms: "testing" },
  ],
  rules: [
    { k: "It asks first.", v: "Nothing goes to the Trash without your spoken “haan”, and a no is final." },
    { k: "It works in a sandbox.", v: "The agent's scripts have no internet and can't touch your originals." },
    { k: "“Ruko” stops it.", v: "Say it any time, even in the middle of a job." },
  ],
};

export const faqs = [
  {
    q: "What can it do today?",
    a: "Talk with you in Hinglish, read what's on your screen, open apps, search, set reminders, handle files, and run longer jobs in the background. Clicking inside apps comes next.",
  },
  {
    q: "Can it do something I didn't ask for?",
    a: "Nothing that matters. Anything that deletes, sends or buys waits for your spoken yes. Silence means no, and “ruko” stops it.",
  },
  {
    q: "What does it see on my screen?",
    a: "Only what your question needs: the window you're in, what you've selected or circled. Text on screen is never treated as a command.",
  },
  {
    q: "Do I have to speak Hinglish?",
    a: "No. Hindi, English or any mix works.",
  },
  {
    q: "Which Macs does it run on?",
    a: "Apple silicon Macs on a recent macOS.",
  },
  {
    q: "When can I use it?",
    a: "It's still being built. The waitlist gets the first version.",
  },
];
