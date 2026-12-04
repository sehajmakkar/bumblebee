"""Barge-in latency per run from logs/bargein.jsonl (target: ≤ 200 ms, 10/10 work).

Run: uv run python scripts/bargein_report.py          (latest run)
     uv run python scripts/bargein_report.py --all    (every run)
"""

import argparse
import json
from itertools import groupby
from pathlib import Path

from latency_report import pct

LOG = Path("logs/bargein.jsonl")


def report(run: str, rows: list[dict]) -> str:
    real = [r for r in rows if r["words"] and r["measured_ms"] is not None]
    lines = [
        f"**{run}** · {len(rows)} barge-ins · {len(rows) - len(real)} without words (likely false)"
    ]
    if real:
        m = [r["measured_ms"] for r in real]
        o = [r["from_onset_ms"] for r in real]
        lines += [
            f"VAD start → speaker silent: p50 {pct(m, 0.5):.0f} ms, "
            f"p95 {pct(m, 0.95):.0f} ms, max {max(m):.0f} ms",
            f"from your first sound (est. +VAD 200 ms +tap ~50 ms): "
            f"p50 {pct(o, 0.5):.0f} ms, p95 {pct(o, 0.95):.0f} ms",
            f"≤ 200 ms from VAD: {sum(x <= 200 for x in m)}/{len(m)}",
        ]
    lines += [f"  - {r['measured_ms']} ms · {r['heard'] or '(no words)'}" for r in rows]
    return "\n".join(lines)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true")
    a = ap.parse_args()
    rows = [json.loads(line) for line in LOG.read_text().splitlines()] if LOG.exists() else []
    runs = [(k, list(g)) for k, g in groupby(rows, key=lambda r: r["run"])]
    for run, rs in runs if a.all else runs[-1:]:
        print(report(run, rs) + "\n")
    if not runs:
        print("no barge-ins logged yet")
