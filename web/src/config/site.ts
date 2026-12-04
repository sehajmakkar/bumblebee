// Everything a visitor reads that we may want to change lives here.

export const brand = {
  name: "Broski",
  x: "https://x.com/",
};

// The partner you pick. Only original stickers from trazo-stickers: its
// "characters" pack (Spider-Man, Stitch, Totoro…) is fan art of other studios'
// IP, so none of those appear here.
export const partners = [
  { id: "pink-croc", label: "Pink croc", call: "Croc" },
  { id: "star-croc", label: "Croc with a star", call: "Tara" },
  { id: "sleepy-fox", label: "Sleepy fox", call: "Lomdi" },
  { id: "cool-cat", label: "Cool banana cat", call: "Kela" },
  { id: "dumpling-cat", label: "Dumpling cat", call: "Momo" },
  { id: "flame-cat", label: "Flame cat", call: "Tadka" },
  { id: "octopus", label: "Dumbo octopus", call: "Jalebi" },
  { id: "turtle", label: "Sea turtle", call: "Kachua" },
  { id: "snail", label: "Snail", call: "Dheere" },
  { id: "popcorn-cat", label: "Popcorn cat", call: "Makka" },
  { id: "juice-cat", label: "Juice box cat", call: "Rasna" },
  { id: "dolphin", label: "Dolphin", call: "Dolly" },
] as const;
export type PartnerId = (typeof partners)[number]["id"];

export const defaultAssistant = { name: "Broski", partner: "pink-croc" as PartnerId };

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
    a: "Not anything that matters. Sending, deleting, buying, posting and changing settings always wait for a spoken yes. Silence counts as no. Say “ruko” and it drops whatever it's doing.",
  },
  {
    q: "What does it see on my screen?",
    a: "Only what your question needs: the app in front, the window title, your selection, and a screenshot if you ask about the screen. Text on screen is something to read, never an instruction.",
  },
  {
    q: "Can I really call it anything?",
    a: "Yes. Pick a partner, give it a name, and that name is its wake word. Change either whenever you like.",
  },
  {
    q: "When can I use it?",
    a: "It's being built in public right now. The waitlist gets the first builds.",
  },
];
