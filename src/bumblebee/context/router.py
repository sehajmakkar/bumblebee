"""Does this turn need the screen, and can text answer it or does it need pixels? (Day 6)

Cheap word rules, no model call: they run on the critical path. Most turns aren't about the
screen and get only a one-line header (~25 tokens), which protects Groq's free-tier budget
(7–8k input tokens/min, C-012). Screen turns get the text block (~400–600 tokens).

    route   when                                               what the LLM gets
    none    no screen words                                    header only
    text    screen words, and the snapshot has readable text   header + selection + text
    vision  pixel words ("design", "chart", "कैसा दिख रहा"),  a screenshot description
            or no readable text

"दिख रहा है?" / "देखो" only say the question is about the screen; with readable text it
stays on text (Dec 7 run: "दिख रहा है क्या?" over 1.5k chars of Terminal went to vision).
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
# "Look" words: the question is about the screen, but text may still answer it
_LOOK = {"दिख", "दिखता", "दिखती", "दिखाई", "देखो", "देख", "look", "looks"}
# Pixels, not text: images, charts, design, layout
_VISUAL = {
    "image",
    "इमेज",
    "photo",
    "फोटो",
    "picture",
    "तस्वीर",
    "design",
    "डिज़ाइन",
    "डिजाइन",
    "color",
    "colour",
    "रंग",
    "layout",
    "chart",
    "चार्ट",
    "graph",
    "ग्राफ",
    "diagram",
    "screenshot",
    "ui",
    "icon",
    "logo",
}
# "how does it look": appearance, not content
_APPEARANCE = ("कैसा दिख", "कैसी दिख", "कैसे दिख", "कैसा लग", "कैसी लग", "how does it look")
_WORD = re.compile(r"[\wऀ-ॿ]+")


def _words(text: str) -> set[str]:
    return {w.lower() for w in _WORD.findall(text.replace("।", " "))}


def about_screen(text: str) -> bool:
    w = _words(text)
    if w & _SCREEN or w & _VISUAL or w & _LOOK:
        return True
    return bool(w & _DEICTIC) and (bool(w & _QUESTION) or text.rstrip().endswith("?"))


# With a deliberate gesture (circle, dwell after moving), these alone make it a screen turn:
# "इसको explain करो", "in dono ko dekho" (concept 20)
_POINTING = _DEICTIC | {"इन", "दोनों", "दोनो", "यहाँ", "यहां", "here", "this", "isko", "ye"}


def deictic(text: str) -> bool:
    return bool(_words(text) & _POINTING)


def wants_vision(text: str) -> bool:
    w = _words(text)
    low = text.lower()
    return bool(w & _VISUAL) or any(a in low for a in _APPEARANCE)


def route(text: str, snap: Snapshot | None, pointing: str = "") -> str:
    """none | text | vision. pointing: the gesture this turn ("circle", "dwell", ...).
    A circle is deliberate enough on its own ("नहीं, @ sign का मतलब" while circling);
    a fresh selection too; a dwell also needs "ये / इसको", since the mouse often just rests."""
    asked = (
        about_screen(text)
        or pointing in ("circle", "selection")
        or (pointing == "dwell" and deictic(text))
    )
    if not asked:
        return "none"
    if wants_vision(text):
        return "vision"
    if snap is not None and snap.has_text():
        return "text"
    return "vision"
