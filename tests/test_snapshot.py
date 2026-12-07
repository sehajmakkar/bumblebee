"""Screen text: secrets never leave the Mac; a terminal's newest lines are what we keep."""

import pytest

from bumblebee.context.snapshot import Snapshot, redact, tail


@pytest.mark.parametrize(
    "secret",
    [
        "sk-proj-abcdefghijklmnopqrstuvwx1234",
        "gsk_abcdefghijklmnopqrstuvwxyz123456",
        "AKIAIOSFODNN7EXAMPLE",
        "ghp_abcdefghijklmnopqrstuvwxyz0123456789",
        "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.dozjgNryP4J3jVmNHl0w5N_XgL0n3I9PlFUP0THsR8U",
        "0123456789abcdef0123456789abcdef01234567",
    ],
)
def test_secrets_redacted(secret):
    out = redact(f"export X={secret} # done")
    assert secret not in out and "[redacted]" in out


def test_key_value_keeps_the_name():  # the LLM can still say "your API key is on screen"
    assert redact("GROQ_API_KEY=abc123xyz") == "GROQ_API_KEY=[redacted]"
    assert redact("password: hunter2!") == "password: [redacted]"


def test_normal_text_untouched():
    text = "TypeError: Cannot read properties of undefined (reading 'map') at App.tsx:42"
    assert redact(text) == text


def test_tail_keeps_newest_lines_from_a_line_start():
    lines = "\n".join(f"line {i}" for i in range(500))
    out = tail(lines, 100)
    assert out.endswith("line 499") and out.startswith("line ") and len(out) <= 100


def test_header_without_permission():
    assert Snapshot(app="Terminal").header() == "app: Terminal"
    s = Snapshot(app="Google Chrome", window="localhost:3000", url="http://localhost:3000/")
    assert s.header() == "app: Google Chrome · window: localhost:3000 · url: http://localhost:3000/"


def test_hover_bubbles_are_not_the_window(monkeypatch):
    # Dec 8: Chrome's 10 KB link-hover bubble was captured instead of the page
    import bumblebee.context.snapshot as snap_mod

    def win(n, pid, w, h, layer=0, alpha=1.0):
        return {
            "kCGWindowNumber": n,
            "kCGWindowOwnerPID": pid,
            "kCGWindowOwnerName": "Chrome",
            "kCGWindowLayer": layer,
            "kCGWindowAlpha": alpha,
            "kCGWindowBounds": {"Width": w, "Height": h},
        }

    windows = [win(1, 7, 320, 24), win(2, 7, 900, 600, alpha=0.0), win(3, 7, 1440, 900)]
    monkeypatch.setattr(snap_mod.Quartz, "CGWindowListCopyWindowInfo", lambda *_: windows)
    assert snap_mod.front_window() == ("Chrome", 7, 3)
    assert snap_mod._window_id(7) == 3
