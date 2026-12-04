// Everything the page says that might change lives here: names, mascots, numbers, links.
// Numbers must come from docs/analysis/ in the main repo. Each one says what it measures.

export const DEFAULT_NAME = "Bumblebee";

export type MascotId = "bee" | "owl" | "cat" | "bot";

export const mascots: { id: MascotId; label: string; blurb: string }[] = [
  { id: "bee", label: "Bee", blurb: "Busy, buzzy, the default." },
  { id: "owl", label: "Owl", blurb: "Up late with you." },
  { id: "cat", label: "Cat", blurb: "Judges your code. Quietly." },
  { id: "bot", label: "Bot", blurb: "Bolts and blinking eyes." },
];

// Names a visitor can tap through in the hero before typing their own.
export const nameIdeas = ["Bumblebee", "Chotu", "Mithu", "Tara", "Pixel", "Babu"];

export const links = {
  // Fill these in to show them in the nav and footer. Empty = hidden.
  x: "",
  github: "",
  devlog: "",
};

/** Measured numbers. Source: docs/analysis/ (Dec 4, 2026 runs). */
export const numbers = {
  v2vP50: 639, // ms, voice-to-voice p50, Groq run 03:04, 10 turns, user's real end of speech → first audio byte
  v2vP95: 844, // ms, same run
  heardP50: 820, // ms, ≈ p50 as heard (adds TTS leading silence + mic tap delay)
  bargeIn: 5, // ms, VAD speech start → speaker silent, p50 of 5 live barge-ins
  bargeInFromSound: 255, // ms, ≈ from your first sound (VAD needs 200 ms of speech)
  interruptions: "11/11", // interruptions that stopped the bot across Dec 4 runs
  // One turn, p50 split (Dec 4 00:36 Cartesia run), ms
  split: [
    { label: "You stop talking", short: "silence", ms: 200 },
    { label: "Speech → text", short: "STT", ms: 185 },
    { label: "Turn check", short: "turn", ms: 4 },
    { label: "Thinks", short: "LLM", ms: 142 },
    { label: "First sentence", short: "clause", ms: 36 },
    { label: "Text → voice", short: "TTS", ms: 81 },
  ],
};

export const stack = {
  stt: "Sarvam saaras:v4 · codemix",
  llm: "Groq qwen3.8-27b · reasoning off",
  tts: "Cartesia sonic-3.6",
  aec: "Apple voice processing (AEC)",
  turn: "Silero VAD + Smart Turn v3",
};
