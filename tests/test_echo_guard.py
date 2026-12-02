"""Echo guard decisions on real strings from the Day 1 runs (C-003)."""

import pytest

from bumblebee.pipeline.echo_guard import is_barge_in, skeleton, words


def test_devanagari_words_stay_whole():
    assert words("अरे यार, Python!") == ["अरे", "यार", "python"]  # \w alone splits at ा


@pytest.mark.parametrize(
    ("a", "b"),
    [
        ("बिल्कुल", "bilkul"),
        ("सही", "sahi"),
        ("हाँ", "haan"),
        ("हां", "हाँ"),
        ("बोलिए", "boliye"),
        ("समझे", "samjhe"),
        ("पाइथन", "python"),
        ("कोड", "code"),
        ("फ़ाइल", "file"),
    ],
)
def test_same_word_across_scripts_and_spellings(a, b):
    assert skeleton(a) == skeleton(b)


# (heard by STT, what the bot was saying) — all echo from run 2, previously false barge-ins
ECHO = [
    ("बिल्कुल सही", "Haan boss, bilkul sahi samjhe!"),
    ("कोई और doubt है", "Batao, koi aur doubt hai ya koi code likhna hai?"),
    ("sentence complete नहीं किया आपने?", "Arre, sentence complete nahi kiya aapne! Kya puchna hai?"),
    ("हां यार,", "हाँ यार, आपकी बात बीच में ही कट गई थी। बताओ, क्या पूछना चाहते हो?"),
    ("बोलिए ना.", "Boliye na, kya help chahiye? Kuch code likh rahe ho kya?"),
    ("हां बस", "Haan batao, kya chal raha hai? Koi code likh rahe ho kya abhi?"),  # misheard echo
    ("अरे यार", "अरे यार, Python में double नाम की कोई चीज़ नहीं होती, float होता है!"),  # run 1
]


@pytest.mark.parametrize(("heard", "bot"), ECHO)
def test_echo_is_ignored(heard, bot):
    assert not is_barge_in(heard, bot)[0]


ASYNC_REPLY = (
    "अरे, Python में async और await code को non-blocking बनाने के लिए होते हैं। "
    "इससे program बिना रुके दूसरे tasks handle कर सकता है।"
)


@pytest.mark.parametrize(
    "heard",
    [
        pytest.param(
            "रुको रुको",
            marks=pytest.mark.xfail(
                reason="text-level limit: रुको (stop) and the bot's रुके share skeleton 'rk' → "
                "needs signal-level AEC (D-012)",
                strict=True,
            ),
        ),
        "nahi yaar mera matlab tuple tha",
        "float nahi bhai tuple ki baat kar raha hoon",
        # real user speech glued onto echo in one transcript (run 2) → still a barge-in
        "इससे program बिना रुके दूसरे के लिए. अच्छा अच्छा, ऐसे ही कह रहे होगे?",
    ],
)
def test_real_interruption_passes(heard):
    assert is_barge_in(heard, ASYNC_REPLY)[0]


def test_empty_transcript():
    assert is_barge_in("", ASYNC_REPLY)[0] is False
