"""Cut-off meter: a silent miscount would hide the endpointing trade-off."""

import asyncio
import json
import time

from bumblebee.pipeline.cutoff_meter import CutoffMeter


def test_quick_resume_counts_slow_one_does_not(tmp_path, monkeypatch):
    now = [100.0]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    m = CutoffMeter(tmp_path / "c.jsonl", "run-1", window_secs=1.5)

    async def go():
        m.turn_stopped("Call apply और bind में।")
        now[0] += 0.1
        await m.turn_started()  # resumed 0.1 s later: cut-off
        m.turn_stopped("ठीक है।")
        now[0] += 4.0
        await m.turn_started()  # 4 s later: a new thought
        await m.turn_started()  # a start with no stop before it: ignored

    asyncio.run(go())
    rows = [json.loads(line) for line in (tmp_path / "c.jsonl").read_text().splitlines()]
    assert (m.turns, m.cutoffs) == (2, 1)
    assert rows == [
        {"run": "run-1", "gap_s": 0.1, "bot_spoke": False, "closed_on": "Call apply और bind में।"}
    ]
