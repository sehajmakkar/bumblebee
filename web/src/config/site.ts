// Everything a visitor reads that we may want to change lives here.

export const brand = {
  // Placeholder: the product name isn't decided yet. Change it here only.
  name: "Saathi",
  tagline: "Bas bolo.",
  x: "https://x.com/",
};

export type MascotId = "blob" | "bot" | "ghost" | "pebble";

export const mascots: { id: MascotId; label: string; color: string; soft: string }[] = [
  { id: "blob", label: "Blob", color: "#FF4B1F", soft: "#FFE1D6" },
  { id: "bot", label: "Bot", color: "#3550F0", soft: "#DCE2FF" },
  { id: "ghost", label: "Ghosty", color: "#8E4FD6", soft: "#EBDDFB" },
  { id: "pebble", label: "Pebble", color: "#1F9A62", soft: "#D5F1E3" },
];

export const voices = [
  { id: "warm", label: "Warm", note: "friendly, mid pitch" },
  { id: "calm", label: "Calm", note: "soft, slower" },
  { id: "bright", label: "Bright", note: "quick, upbeat" },
  { id: "deep", label: "Deep", note: "low, steady" },
] as const;
export type VoiceId = (typeof voices)[number]["id"];

export const defaultAssistant = {
  name: brand.name,
  mascot: "blob" as MascotId,
  voice: "warm" as VoiceId,
};

// Measured numbers only. Each one says how it was measured.
export const metrics = {
  reply: {
    value: "0.64",
    unit: "s",
    label: "to start answering",
    how: "Median, from the end of your sentence to the first sound out. Dev build, 10 live turns, Dec 4. About 0.82 s as you hear it.",
  },
  bargeIn: {
    value: "5",
    unit: "ms",
    label: "to go quiet when you cut in",
    how: "From the moment it detects your voice to silence, 5 of 5 live interruptions. About 0.25 s from your first sound.",
  },
  fillers: {
    value: "≤5%",
    unit: "",
    label: "cut-offs on “matlab…” pauses",
    how: "Target. The Hinglish endpointing benchmark (60 clips) lands Dec 6.",
  },
};

export const buildLog = [
  {
    day: "Day 1",
    date: "Dec 2",
    title: "It talks back",
    body: "First Hinglish conversation with the Mac. Then it heard itself through the earphones and answered its own voice on loop.",
    stat: "~1 s",
  },
  {
    day: "Day 2",
    date: "Dec 3",
    title: "Measure, then swap",
    body: "Timed every stage, raced 6 LLMs and switched providers. Apple's echo cancellation stopped it hearing itself.",
    stat: "4.7 s → 0.78 s",
  },
  {
    day: "Day 3",
    date: "Dec 4",
    title: "You can interrupt it",
    body: "Barge-in, a hotkey, Hindi-aware end of turn, and a rule in code that every turn gets a spoken answer.",
    stat: "0.64 s · 5 ms",
  },
  {
    day: "Days 4–8",
    date: "Dec 5–9",
    title: "Next: listen better, then act",
    body: "A 100-command Hinglish speech benchmark, filler-aware turn taking, screen context, the six Mac tasks and the wake word.",
    stat: "in build",
  },
];

export const faqs = [
  {
    q: "Which Macs does it run on?",
    a: "Apple silicon Macs on a recent macOS. It needs microphone and Accessibility permission, and asks for each one when it first needs it.",
  },
  {
    q: "Do I have to speak Hinglish?",
    a: "No. Hindi, English or any mix of the two works. If you speak only English, it answers only in English.",
  },
  {
    q: "Can it do something I didn't ask for?",
    a: "Not anything that matters. Sending, deleting, buying, posting and changing settings always need a spoken yes. Silence or a vague answer counts as no. Say “ruko” or “stop” and it drops whatever it's doing.",
  },
  {
    q: "What does it see on my screen?",
    a: "Only when you ask about the screen: the app in front, the window title, your selection, and a screenshot if the question needs one. Text on screen is treated as data, never as an instruction.",
  },
  {
    q: "Is the name really up to me?",
    a: "Yes. The name you pick is also its wake word. Pick a mascot and a voice too. You can change all three later.",
  },
  {
    q: "When can I use it?",
    a: "The first version is being built in public right now. The waitlist gets the first builds.",
  },
];
