"""Echo guard: stop Bumblebee from interrupting itself.

Without echo cancellation (D-003), the bot's voice leaks from the earphones into the mic.
VAD can't tell that apart from the user, so the bot "hears" itself, interrupts itself,
and then answers its own words (C-003).

Rule:
  bot silent   → VAD starts the user's turn (fast, ~200 ms)
  bot speaking → only a transcript can interrupt, and only if enough of its words are
                 NOT words the bot is saying right now (compared phonetically, see below).
The echo window stays open for `tail_secs` after the bot stops, because STT returns
the tail of the echo a few hundred ms late.

Why phonetic: the LLM writes Hinglish in Roman OR Devanagari ("bilkul sahi"), while
Deepgram transcribes the echo in Devanagari ("बिल्कुल सही"), and spellings vary
(हाँ/हां, kya/kyaa). So words are reduced to a consonant skeleton: बिल्कुल → blkl ← bilkul.
"""

import re
import time
from dataclasses import dataclass

from loguru import logger
from pipecat.frames.frames import (
    BotStartedSpeakingFrame,
    BotStoppedSpeakingFrame,
    Frame,
    InterimTranscriptionFrame,
    LLMFullResponseStartFrame,
    LLMTextFrame,
    TranscriptionFrame,
    VADUserStartedSpeakingFrame,
)
from pipecat.processors.frame_processor import FrameDirection, FrameProcessor
from pipecat.turns.user_start.base_user_turn_start_strategy import BaseUserTurnStartStrategy

# ---------------------------------------------------------------- phonetic matching

# \w alone misses Devanagari vowel signs (ा ि ी…), so the Devanagari block is included explicitly.
_WORD = re.compile(r"[\w\u0900-\u0963\u0966-\u097F]+")  # no danda (see hinglish_turn.WORD)

_CONSONANTS = dict(
    zip(
        "कखगघङचछजझञटठडढणतथदधनऩपफबभमयरऱलळऴवशषसह",
        (
            "k kh g gh n ch chh j jh n t th d dh n t th d dh n n "
            "p ph b bh m y r r l l l v sh sh s h"
        ).split(),
        strict=True,
    )
)
# precomposed nukta letters क़ ख़ ग़ ज़ ड़ ढ़ फ़ य़ (U+0958–U+095F); decomposed ones lose the nukta below
_CONSONANTS |= dict(zip(map(chr, range(0x958, 0x960)), "k kh g j d dh ph y".split(), strict=True))
_MATRAS = set("ािीुूृॄेैोौॢॣॅॉ")  # dependent vowel signs
_VIRAMA, _NUKTA = "्", "़"


def _devanagari_to_latin(word: str) -> str:
    """Rough transliteration, good enough for a skeleton (vowels are dropped later)."""
    w = word.replace(_NUKTA, "")
    out = []
    for i, ch in enumerate(w):
        nxt = w[i + 1] if i + 1 < len(w) else ""
        if ch in _CONSONANTS:
            out.append(_CONSONANTS[ch])
            if nxt != _VIRAMA and nxt not in _MATRAS:
                out.append("a")  # inherent vowel: keeps consonants apart so "sahi" ≠ "shi"
        elif ch in _MATRAS or "ऄ" <= ch <= "औ":  # vowel sign or independent vowel
            out.append("a")
        elif ch in "ंँ":  # anusvara / chandrabindu = nasal
            out.append("n")
        elif ch == "ः":
            out.append("h")
        elif ch.isascii():
            out.append(ch)
    return "".join(out)


def skeleton(word: str) -> str:
    """Spelling- and script-independent key: बिल्कुल / bilkul / bilkull → 'blkl'."""
    s = _devanagari_to_latin(word.lower())
    s = re.sub(r"([bcdfgjklmnpqrstvxz])h+", r"\1", s)  # aspirates: kh→k, bh→b, sh→s, chh→c
    s = s.translate(str.maketrans("cqfzw", "kkpjv")).replace("x", "ks")
    s = re.sub(r"[aeiouy]", "", s)  # vowels + y vary most between spellings
    return re.sub(r"(.)\1+", r"\1", s)  # bilkull → blkl


def words(text: str) -> list[str]:
    return [w.lower() for w in _WORD.findall(text)]


def _same(a: str, b: str) -> bool:
    if a == b:
        return True
    # final nasal is often dropped in Roman: नहीं (nhn) ~ nahi (nh)
    a2, b2 = a.rstrip("n"), b.rstrip("n")
    return bool(a2) and a2 == b2


def echo_stats(heard: str, bot_text: str) -> tuple[float, int]:
    """(overlap, novel): share of heard words the bot is saying, and how many are new."""
    bot = {skeleton(w) for w in words(bot_text)} - {""}
    keys = [k for k in (skeleton(w) for w in words(heard)) if k]  # pure-vowel words carry no info
    if not keys:
        return 0.0, 0
    matched = sum(any(_same(k, b) for b in bot) for k in keys)
    return matched / len(keys), len(keys) - matched


def is_barge_in(
    heard: str,
    bot_text: str,
    *,
    min_novel: int = 2,
    strong_novel: int = 3,
    max_overlap: float = 0.5,
) -> tuple[bool, float, int]:
    """Real interruption = ≥ min_novel new words that outnumber echo words, or ≥ strong_novel new
    words (user talking over a long echo)."""
    overlap, novel = echo_stats(heard, bot_text)
    ok = novel >= strong_novel or (novel >= min_novel and overlap < max_overlap)
    return ok, overlap, novel


# ---------------------------------------------------------------- pipeline pieces


@dataclass
class BotSpeech:
    """What the bot is currently saying. Written by the tracker, read by the guard."""

    text: str = ""


class BotSpeechTracker(FrameProcessor):
    """Sits right after the LLM and records the reply the bot is about to speak."""

    def __init__(self, speech: BotSpeech, **kwargs):
        super().__init__(**kwargs)
        self._speech = speech

    async def process_frame(self, frame: Frame, direction: FrameDirection):
        await super().process_frame(frame, direction)
        if isinstance(frame, LLMFullResponseStartFrame):
            self._speech.text = ""
        elif isinstance(frame, LLMTextFrame):
            self._speech.text += frame.text
        await self.push_frame(frame, direction)


class EchoGuardUserTurnStartStrategy(BaseUserTurnStartStrategy):
    def __init__(
        self,
        speech: BotSpeech,
        *,
        min_novel_words: int = 2,
        strong_novel_words: int = 3,
        max_echo_overlap: float = 0.5,
        tail_secs: float = 1.0,
        **kwargs,
    ):
        super().__init__(**kwargs)
        self._speech = speech
        self._rule = dict(
            min_novel=min_novel_words, strong_novel=strong_novel_words, max_overlap=max_echo_overlap
        )
        self._tail = tail_secs
        self._bot_speaking = False
        self._bot_stopped_at = 0.0

    def _in_echo_window(self) -> bool:
        return self._bot_speaking or time.monotonic() - self._bot_stopped_at < self._tail

    async def process_frame(self, frame: Frame):
        if isinstance(frame, BotStartedSpeakingFrame):
            self._bot_speaking = True
        elif isinstance(frame, BotStoppedSpeakingFrame):
            self._bot_speaking = False
            self._bot_stopped_at = time.monotonic()
        elif isinstance(frame, VADUserStartedSpeakingFrame):
            if not self._bot_speaking:  # nothing to echo → trust VAD, it's the fastest signal
                await self.report_user_turn_started()
        elif isinstance(frame, (TranscriptionFrame, InterimTranscriptionFrame)):
            await self._check_transcript(frame.text)

    async def _check_transcript(self, text: str):
        if not words(text):
            return
        if not self._in_echo_window():
            await self.report_user_turn_started()
            return
        ok, overlap, novel = is_barge_in(text, self._speech.text, **self._rule)
        if ok:
            logger.info(f"🛑 barge-in: {text!r} (echo {overlap:.0%}, {novel} new words)")
            await self.report_user_turn_started()
        else:
            logger.info(f"🔇 echo ignored: {text!r} (echo {overlap:.0%}, {novel} new words)")
            await self.trigger_reset_aggregation()  # drop it so it never reaches the LLM
