from datetime import datetime

import pytest

from bumblebee.agent.tools import _reminder_done, resolve_when, spoken_when

NOW = datetime(2026, 12, 9, 14, 0)  # Wednesday afternoon
NIGHT = datetime(2026, 12, 9, 1, 55)  # after midnight, before sleep


def at(**a):
    return resolve_when(a, NOW)


def test_tomorrow_evening():
    assert at(day="tomorrow", time="17:00") == datetime(2026, 12, 10, 17, 0)


def test_after_midnight_tomorrow_means_today():
    assert resolve_when({"day": "kal", "time": "17:00"}, NIGHT) == datetime(2026, 12, 9, 17, 0)


def test_no_day_and_time_passed_moves_to_tomorrow():
    assert at(time="09:30") == datetime(2026, 12, 10, 9, 30)


def test_weekday_is_next_occurrence_never_today():
    assert at(day="wednesday", time="10:00") == datetime(2026, 12, 16, 10, 0)
    assert at(day="friday", time="10:00") == datetime(2026, 12, 11, 10, 0)


def test_day_of_month_rolls_to_next_month():
    assert at(day="5", time="10:00") == datetime(2027, 1, 5, 10, 0)
    assert at(day="15", time="10:00") == datetime(2026, 12, 15, 10, 0)


def test_in_minutes_and_pm():
    assert at(in_minutes=10) == datetime(2026, 12, 9, 14, 10)
    assert at(day="today", time="5 pm") == datetime(2026, 12, 9, 17, 0)


@pytest.mark.parametrize(
    "a",
    [{"day": "today", "time": "09:00"}, {"day": "someday", "time": "10:00"}, {"day": "tomorrow"},
     {"time": "25:00"}, {"day": "2028-01-01", "time": "10:00"}, {"in_minutes": 0}],
)  # fmt: skip
def test_bad_slots_fail(a):
    with pytest.raises(RuntimeError):
        resolve_when(a, NOW)


def test_spoken_when():
    assert spoken_when(datetime(2026, 12, 10, 17, 0), NOW) == "कल, 10 December, शाम 5 बजे"
    assert spoken_when(datetime(2026, 12, 9, 17, 0), NIGHT) == "आज, 9 December, शाम 5 बजे"
    assert spoken_when(datetime(2026, 12, 11, 7, 30), NOW).startswith(
        "शुक्रवार, 11 December, सुबह 7:30"
    )


def test_done_line_reads_the_result():
    line = _reminder_done(
        {"title": "पानी पीना"}, "reminder 'पानी पीना' set for Thursday 2026-12-10T17:00"
    )
    assert "10 December" in line and "पानी पीना" in line
