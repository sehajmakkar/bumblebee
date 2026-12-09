"""The agent's result line, made speakable (Dec 10 eval: 11/32 lines came back in Roman
Hinglish, "PDF compress ho gayi, usi folder mein", which Cartesia reads with an English accent).

The voice persona writes Hindi in Devanagari and English in Latin (D-008); the agent's line
skips that LLM and goes straight to TTS, so the same rule is applied here, in code:
- Roman Hindi function words → Devanagari from a fixed table (no model call, no latency).
  Only unambiguous words: "do", "to", "hi", "kam" are English too and are left alone.
- Where the file went is said by code, from the real delivery, not by the model (which
  never sees the move and said "out folder में").
"""

import re
from pathlib import Path

ROMAN_HINDI = {
    # verbs and auxiliaries
    "ho": "हो", "hua": "हुआ", "hui": "हुई", "hue": "हुए", "gaya": "गया", "gayi": "गई",
    "gai": "गई", "gaye": "गए", "gayin": "गईं", "hai": "है", "hain": "हैं", "tha": "था",
    "thi": "थी", "the": None, "kar": "कर", "karo": "करो", "karein": "करें", "karke": "करके",
    "karna": "करना", "karne": "करने", "kiya": "किया", "kiye": "किए", "ki": "की", "diya": "दिया",
    "di": "दी", "diye": "दिए", "de": "दे", "dena": "देना", "raha": "रहा", "rahi": "रही",
    "rahe": "रहे", "sakta": "सकता", "sakti": "सकती", "sake": "सके", "paya": "पाया", "payi": "पाई",
    "paaya": "पाया", "mil": "मिल", "mili": "मिली", "mila": "मिला", "milegi": "मिलेगी",
    "milega": "मिलेगा", "jayegi": "जाएगी", "jayega": "जाएगा", "jayengi": "जाएँगी",
    "jayenge": "जाएँगे", "ban": "बन", "bana": "बना", "bani": "बनी", "bane": "बने", "banayi": "बनाई",
    "daal": "डाल", "dal": "डाल", "rakh": "रख", "rakhi": "रखी", "rakha": "रखा", "rakhe": "रखे",
    "dekh": "देख", "dekho": "देखो", "dekhein": "देखें", "likh": "लिख", "likha": "लिखा",
    "likhi": "लिखी", "bhej": "भेज", "chahiye": "चाहिए", "hogi": "होगी", "hoga": "होगा",
    # postpositions and connectors
    "mein": "में", "me": "में", "main": None, "se": "से", "ka": "का", "ke": "के", "ko": "को",
    "par": "पर", "pe": "पे", "liye": "लिए", "ne": "ने", "aur": "और", "ya": "या", "bhi": "भी",
    "toh": "तो", "kyunki": "क्योंकि", "lekin": "लेकिन", "phir": "फिर", "jaise": "जैसे",
    # pronouns, quantities, the rest
    "usi": "उसी", "isi": "इसी", "yeh": "ये", "ye": "ये", "woh": "वो", "wo": "वो", "is": None,
    "iska": "इसका", "uska": "उसका", "isme": "इसमें", "usme": "उसमें", "sab": "सब",
    "sabhi": "सभी", "saari": "सारी", "saare": "सारे", "sari": "सारी", "dono": "दोनों",
    "donon": "दोनों", "teeno": "तीनों", "teenon": "तीनों", "ek": "एक", "teen": "तीन",
    "naam": "नाम", "kuch": "कुछ", "koi": "कोई", "sirf": "सिर्फ़", "bahut": "बहुत",
    "zyada": "ज़्यादा", "chhota": "छोटा", "chhoti": "छोटी", "bada": "बड़ा", "badi": "बड़ी",
    "nahi": "नहीं", "nahin": "नहीं", "mana": "मना", "maaf": "माफ़", "theek": "ठीक",
    "haan": "हाँ", "abhi": "अभी", "ab": "अब", "pehle": "पहले", "baad": "बाद", "wahi": "वही",
    "yahi": "यही", "wala": "वाला", "wali": "वाली", "wale": "वाले", "kitna": "कितना",
    "kitne": "कितने", "kya": "क्या", "kaise": "कैसे", "aap": "आप", "tum": "तुम",
    "aapka": "आपका", "aapki": "आपकी", "mujhe": "मुझे", "taiyaar": "तैयार", "alag": "अलग",
    "kul": "कुल", "hisaab": "हिसाब", "jagah": "जगह", "andar": "अंदर",
}  # fmt: skip
_TABLE = {k: v for k, v in ROMAN_HINDI.items() if v}
_WORD = re.compile(r"[A-Za-z]+")
# The model's idea of where results are; code knows better (see `with_place`)
_MARKS = "[\u0900-\u0903\u093a-\u094f\u0962\u0963]*"  # vowel signs, nasal marks
_PLACE = re.compile(
    r",?\s*(?:(?:the\s+)?(?:out|output)\s+folder|उसी\s+folder|इसी\s+folder|Downloads)"
    rf"(?:\s+(?:में|मे|पे|पर){_MARKS})?"
    r"(?:\s+(?:saved|save)(?![A-Za-z]))?"
    rf"(?:\s+(?:कर|हो|है|हैं|दी|दिया|दीं|गई|गया|गईं|गए|रखी|रखा|रखे){_MARKS}"
    r"(?![\u0904-\u0939\u0958-\u0961]))*",  # …not inside a word
    re.IGNORECASE,
)
NAME_MAX = 30  # longer names are skipped: a 60-char screenshot name took 7.9 s to say (Dec 9)


def devanagari(line: str) -> str:
    """'PDF compress ho gayi, usi folder mein' → 'PDF compress हो गई, उसी folder में'."""
    return _WORD.sub(lambda m: _TABLE.get(m[0].lower(), m[0]), line)


def with_place(line: str, delivered: list[Path], next_to_inputs: bool) -> str:
    """Drop the model's guess about the folder, then say where the files really went."""
    if not delivered:
        return line
    core = _PLACE.sub("", line).strip().rstrip("।.!").strip().rstrip(",").strip()
    where = "उसी folder में" if next_to_inputs else "Downloads में"
    name = delivered[0].stem if len(delivered) == 1 else ""
    named = "नाम से" in core or delivered[0].name.lower() in core.lower()
    if named or len(name) > NAME_MAX:  # the model already named it, or too long to say
        name = ""
    return f"{core}, '{name}' नाम से, {where}।" if name else f"{core}, {where}।"


def speakable(line: str, delivered: list[Path], next_to_inputs: bool) -> str:
    return with_place(devanagari(line.replace("**", "").strip()), delivered, next_to_inputs)
