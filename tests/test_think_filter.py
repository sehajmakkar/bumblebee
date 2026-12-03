"""ThinkStripper: reasoning must never reach TTS (C-009)."""

from bumblebee.pipeline.think_filter import ThinkStripper


def run(chunks: list[str]) -> str:
    s = ThinkStripper()
    return "".join(s.feed(c) for c in chunks) + s.flush()


def test_plain_text_passes():
    assert run(["हाँ भाई, ", "सब ठीक है।"]) == "हाँ भाई, सब ठीक है।"


def test_think_block_dropped():
    assert run(["<think>user wants a greeting</think>", "Bye bye!"]) == "Bye bye!"


def test_tags_split_across_chunks():
    assert run(["<th", "ink>plan the reply</th", "ink>ठीक है भाई"]) == "ठीक है भाई"


def test_stray_close_from_live_run():
    # the Dec 4 00:46:54 stream: draft, then a closing tag with no opening, then the answer
    s = ThinkStripper()
    out = s.feed("achha theek hai. ") + s.feed("</think>") + s.feed("ठीक है भाई!") + s.flush()
    assert "think" not in out and out.endswith("ठीक है भाई!")
    assert s.stray_closes == 1


def test_lone_angle_bracket_is_not_eaten():
    assert run(["a <", "b"]) == "a <b"


def test_unclosed_block_drops_the_rest():
    assert run(["Hi. <think>never closed"]) == "Hi. "
