"""Hinglish STT metrics: normalizer, WER/CER, and code-switch error breakdown.

Why plain WER isn't enough for Hinglish: the same spoken word has several "right" spellings.
"screen" vs "स्क्रीन" (script), "हाँ" vs "हां" (chandrabindu vs anusvara), "ज़रूर" vs "जरूर"
(nukta), "2" vs "दो" (numbers). Count those as errors and the benchmark measures spelling
conventions, not hearing. So:

1. `normalize()` removes differences that never change meaning (case, punctuation, nukta on
   क ख ग ज फ, chandrabindu, number words → digits).
2. `score()` aligns reference and hypothesis words and labels every error:
     - script  : right word, wrong script (other script, same phonetic skeleton: screen ↔ स्क्रीन)
     - sub/ins/del : a real recognition error
   and splits errors by the reference word's language (EN = Latin script, HI = Devanagari)
   and by whether the word sits at a code-switch point (its neighbour is the other language).

Reported per provider: WER, CER, "phonetic WER" (script errors forgiven), EN vs HI error
rates, switch-point error rate.
"""

import re
import unicodedata
from dataclasses import dataclass, field

from bumblebee.pipeline.echo_guard import skeleton

_NUKTA = "़"
_SOFT_NUKTA = set("कखगजफ")  # nukta on these is optional in everyday spelling; ड़ ढ़ are kept
_PUNCT = re.compile(r"[^\w\sऀ-ॣ०-ॿ]")  # everything but letters/digits
_NUMBERS = {
    **dict.fromkeys(["zero", "शून्य"], "0"),
    **dict.fromkeys(["one", "एक"], "1"),
    **dict.fromkeys(["two", "दो"], "2"),
    **dict.fromkeys(["three", "तीन"], "3"),
    **dict.fromkeys(["four", "चार"], "4"),
    **dict.fromkeys(["five", "पांच", "पाँच"], "5"),
    **dict.fromkeys(["six", "छह", "छः", "छे"], "6"),
    **dict.fromkeys(["seven", "सात"], "7"),
    **dict.fromkeys(["eight", "आठ"], "8"),
    **dict.fromkeys(["nine", "नौ"], "9"),
    **dict.fromkeys(["ten", "दस"], "10"),
}
_DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")


def normalize(text: str) -> list[str]:
    """Reference/hypothesis text → comparable words (see module docstring for the rules)."""
    t = unicodedata.normalize("NFC", text).lower().translate(_DEVANAGARI_DIGITS)
    t = unicodedata.normalize("NFD", t)  # split precomposed nukta letters (क़ → क + ़)
    t = re.sub(f"([{''.join(_SOFT_NUKTA)}]){_NUKTA}", r"\1", t)
    t = unicodedata.normalize("NFC", t).replace("ँ", "ं")  # ँ → ं
    t = re.sub(r"(\d)[.,](\d)", r"\1\2", t)  # 3.12 / 1,000 stay one token
    t = _PUNCT.sub(" ", t)  # । ॥ , ? ! - ' etc.
    return [_NUMBERS.get(w, w) for w in t.split()]


def lang(word: str) -> str:
    return "hi" if re.search(r"[ऀ-ॿ]", word) else "en"


def _edits(a: list, b: list) -> int:
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y)))
        prev = cur
    return prev[-1]


def align(ref: list[str], hyp: list[str]) -> list[tuple[str, str | None, str | None]]:
    """Levenshtein alignment → [(op, ref_word, hyp_word)], op in ok/sub/ins/del."""
    n, m = len(ref), len(hyp)
    d = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        d[i][0] = i
    for j in range(m + 1):
        d[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            d[i][j] = min(
                d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (ref[i - 1] != hyp[j - 1])
            )
    out, i, j = [], n, m
    while i or j:
        if i and j and d[i][j] == d[i - 1][j - 1] + (ref[i - 1] != hyp[j - 1]):
            out.append(("ok" if ref[i - 1] == hyp[j - 1] else "sub", ref[i - 1], hyp[j - 1]))
            i, j = i - 1, j - 1
        elif i and d[i][j] == d[i - 1][j] + 1:
            out.append(("del", ref[i - 1], None))
            i -= 1
        else:
            out.append(("ins", None, hyp[j - 1]))
            j -= 1
    return out[::-1]


@dataclass
class Score:
    """Counts for one clip or (summed) a whole provider run."""

    ref_words: int = 0
    ref_chars: int = 0
    char_edits: int = 0
    sub: int = 0
    ins: int = 0
    dels: int = 0
    script: int = 0  # subs that are the same word in another script/spelling
    by_lang: dict = field(default_factory=lambda: {"en": [0, 0], "hi": [0, 0]})  # [errors, n]
    switch: list = field(default_factory=lambda: [0, 0])  # [errors, n] at code-switch points

    def __add__(self, o: "Score") -> "Score":
        s = Score(
            self.ref_words + o.ref_words,
            self.ref_chars + o.ref_chars,
            self.char_edits + o.char_edits,
            self.sub + o.sub,
            self.ins + o.ins,
            self.dels + o.dels,
            self.script + o.script,
        )
        for k in ("en", "hi"):
            s.by_lang[k] = [a + b for a, b in zip(self.by_lang[k], o.by_lang[k], strict=True)]
        s.switch = [a + b for a, b in zip(self.switch, o.switch, strict=True)]
        return s

    @property
    def wer(self) -> float:
        return (self.sub + self.ins + self.dels) / max(1, self.ref_words)

    @property
    def phonetic_wer(self) -> float:
        """WER that forgives right-word-wrong-script ("स्क्रीन" for "screen")."""
        return (self.sub - self.script + self.ins + self.dels) / max(1, self.ref_words)

    @property
    def cer(self) -> float:
        return self.char_edits / max(1, self.ref_chars)

    def rate(self, pair: list) -> float:
        return pair[0] / max(1, pair[1])


def score(reference: str, hypothesis: str) -> Score:
    ref, hyp = normalize(reference), normalize(hypothesis)
    s = Score(ref_words=len(ref))
    ref_s, hyp_s = " ".join(ref), " ".join(hyp)
    s.ref_chars, s.char_edits = len(ref_s), _edits(list(ref_s), list(hyp_s))
    langs = [lang(w) for w in ref]
    at_switch = [
        (i > 0 and langs[i - 1] != langs[i]) or (i + 1 < len(ref) and langs[i + 1] != langs[i])
        for i in range(len(ref))
    ]
    i = 0  # index into ref
    for op, r, h in align(ref, hyp):
        if op == "ins":
            s.ins += 1
            continue
        bad = op != "ok"
        if op == "sub":
            s.sub += 1
            # Only across scripts: the skeleton drops vowels, so within one script it would
            # forgive real errors (कम ↔ काम both → "km").
            s.script += lang(r) != lang(h) and bool(skeleton(r)) and skeleton(r) == skeleton(h)
        elif op == "del":
            s.dels += 1
        s.by_lang[langs[i]][0] += bad
        s.by_lang[langs[i]][1] += 1
        if at_switch[i]:
            s.switch[0] += bad
            s.switch[1] += 1
        i += 1
    return s
