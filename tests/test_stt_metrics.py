"""STT metrics: a silent bug here would make the whole benchmark wrong."""

import pytest

from bumblebee.stt_metrics import align, normalize, score


@pytest.mark.parametrize(
    ("a", "b"),
    [
        ("हाँ, ठीक है।", "हां ठीक है"),  # chandrabindu vs anusvara, danda, comma
        ("ज़रूर फ़ाइल", "जरूर फाइल"),  # optional nukta
        ("Chrome खोलो!", "chrome खोलो"),  # case + punctuation
        ("दो प्लस दो", "2 प्लस 2"),  # number words
        ("२ बजे", "2 बजे"),  # Devanagari digits
        ("Python 3.12", "python 312"),  # decimals stay one token
    ],
)
def test_normalize_equivalent(a, b):
    assert normalize(a) == normalize(b)


def test_nukta_kept_on_retroflex_flap():  # पढ़ ≠ पड़: ड़/ढ़ are real letters
    assert normalize("पढ़ो") != normalize("पडो")


def test_align_ops():
    ops = [op for op, *_ in align("a b c d".split(), "a x c d e".split())]
    assert ops == ["ok", "sub", "ok", "ok", "ins"]


def test_perfect():
    s = score("Chrome खोलो और YouTube चलाओ", "chrome खोलो और youtube चलाओ।")
    assert s.wer == 0 and s.cer == 0


def test_wrong_script_is_a_script_error_not_a_miss():
    s = score("screen पे क्या है", "स्क्रीन पे क्या है")
    assert s.wer == 0.25 and s.script == 1 and s.phonetic_wer == 0
    assert s.by_lang["en"] == [1, 1] and s.by_lang["hi"] == [0, 3]
    assert s.switch == [1, 2]  # "screen" and "पे" sit at the EN→HI switch


def test_real_error_counts():
    s = score("volume कम करो", "वॉल्यूम काम करो")  # volume → script error, कम → काम real error
    assert s.sub == 2 and s.script == 1
    assert s.wer == pytest.approx(2 / 3) and s.phonetic_wer == pytest.approx(1 / 3)


def test_deletion_and_insertion():
    s = score("कल सुबह नौ बजे reminder लगाओ", "कल सुबह 9 बजे का reminder लगाओ")
    assert (s.sub, s.ins, s.dels) == (0, 1, 0)  # नौ == 9 after normalizing; "का" inserted
    s = score("Spotify पे song चलाओ", "पे song चलाओ")
    assert s.dels == 1 and s.by_lang["en"] == [1, 2]


def test_scores_add_up():
    total = score("a b", "a x") + score("c d e", "c d e")
    assert total.ref_words == 5 and total.wer == pytest.approx(1 / 5)
