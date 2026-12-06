"""Does this turn need the screen, and can text answer it or does it need pixels? (Day 6)

Cheap word rules, no model call: they run on the critical path. Most turns aren't about the
screen and get only a one-line header (~25 tokens), which protects Groq's free-tier budget
(7–8k input tokens/min, C-012). Screen turns get the text block (~400–600 tokens).

    route   when                                               what the LLM gets
    none    no screen words                                    header only
    text    screen words, and the snapshot has readable text   header + selection + text
    vision  visual words ("दिख", "design"), or no text         a screenshot description
"""

import re

from bumblebee.context.snapshot import Snapshot

# Words that point at the screen on their own (Hinglish as Sarvam writes it: Devanagari + English)
_SCREEN = {
    "screen",
    "स्क्रीन",
    "error",
    "एरर",
    "errors",
    "warning",
    "selected",
    "select",
    "सेलेक्ट",
    "highlighted",
    "terminal",
    "टर्मिनल",
    "page",
    "पेज",
    "tab",
    "window",
    "विंडो",
    "code",
    "कोड",
    "file",
    "फाइल",
    "function",
    "line",
    "लाइन",
    "output",
    "message",
    "मैसेज",
    "email",
    "mail",
    "यहाँ",
    "यहां",
    "here",
    "this",
    "isme",
    "इसमें",
    "ऊपर",
    "नीचे",
    "open",
    "खुला",
    "खुली",
}
# "ये/यह/इस" only count together with a question: "ये क्या है?" yes, "ये बताओ कल…" no
_DEICTIC = {"ये", "यह", "इस", "इसे", "इसको", "इसका", "इसकी", "इसके", "वो", "these", "that"}
_QUESTION = {"क्या", "क्यों", "कैसे", "कौन", "कहाँ", "कहां", "what", "why", "how", "which"}
# Pixels, not text: looks, images, layout
_VISUAL = {
    "दिख",
    "दिखता",
    "दिखती",
    "दिख रहा",
    "देखो",
    "देख",
    "look",
    "looks",
    "image",
    "photo",
    "picture",
    "तस्वीर",
    "design",
    "डिज़ाइन",
    "color",
    "colour",
    "रंग",
    "layout",
    "chart",
    "graph",
    "diagram",
    "screenshot",
    "ui",
}
_WORD = re.compile(r"[\wऀ-ॿ]+")


def _words(text: str) -> set[str]:
    return {w.lower() for w in _WORD.findall(text.replace("।", " "))}


def about_screen(text: str) -> bool:
    w = _words(text)
    if w & _SCREEN or w & _VISUAL:
        return True
    return bool(w & _DEICTIC) and (bool(w & _QUESTION) or text.rstrip().endswith("?"))


def wants_vision(text: str) -> bool:
    w = _words(text)
    return bool(w & _VISUAL) or "दिख रहा" in text or "कैसा लग" in text


def route(text: str, snap: Snapshot | None) -> str:
    """none | text | vision"""
    if not about_screen(text):
        return "none"
    if wants_vision(text):
        return "vision"
    if snap is not None and snap.has_text():
        return "text"
    return "vision"
