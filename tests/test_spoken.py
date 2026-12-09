"""The agent's result line goes straight to TTS: Hindi in Devanagari, the real location."""

from pathlib import Path

import pytest

from bumblebee.agent.spoken import devanagari, speakable

F = [Path("/u/Docs/scan-compressed.pdf")]


@pytest.mark.parametrize("roman, dev", [
    ("PDF compress ho gayi, 2.8 MB se 965 KB", "PDF compress हो गई, 2.8 MB से 965 KB"),
    ("Amount column ka total 48,250 hai.", "Amount column का total 48,250 है."),
    ("original delete nahi kiya kyunki user ne mana kiya",
     "original delete नहीं किया क्योंकि user ने मना किया"),
    ("Friday off ka email clipboard par daal diya hai",
     "Friday off का email clipboard पर डाल दिया है"),
])  # fmt: skip
def test_roman_hindi_to_devanagari(roman, dev):
    assert devanagari(roman) == dev


def test_english_words_stay():
    s = "Text file successfully converted to PDF, do check it"
    assert devanagari(s) == s


@pytest.mark.parametrize("model, files, said", [
    ("PDF compress ho gayi, usi folder mein.", F,
     "PDF compress हो गई, 'scan-compressed' नाम से, उसी folder में।"),
    ("PDF compress हो गई, out folder में save कर दी।", F,
     "PDF compress हो गई, 'scan-compressed' नाम से, उसी folder में।"),
    ("Photos resize ho gayi hain 1200 pixels width pe, usi folder mein saved hain.",
     [Path("/u/a.jpg"), Path("/u/b.jpg")],
     "Photos resize हो गई हैं 1200 pixels width पे, उसी folder में।"),
    ("Files zip ho gaye, files.zip naam se", [Path("/u/files.zip")],
     "Files zip हो गए, files.zip नाम से, उसी folder में।"),
    ("PDF compress हो गई", [Path("/u/Screenshot 2026-12-09 at 3.24.14 PM-compressed.pdf")],
     "PDF compress हो गई, उसी folder में।"),
    ("LinkedIn post draft Notes mein save ho gaya.", [],
     "LinkedIn post draft Notes में save हो गया."),
])  # fmt: skip
def test_location_comes_from_code(model, files, said):
    assert speakable(model, files, next_to_inputs=True) == said


def test_downloads_when_no_file_was_chosen():
    assert speakable("Report ban gayi", [Path("/d/report.pdf")], False) == (
        "Report बन गई, 'report' नाम से, Downloads में।"
    )
