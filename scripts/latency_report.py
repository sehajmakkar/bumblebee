"""Per-session latency report from logs/turns.jsonl: p50 / p95 / max per stage.

A "session" = one `uv run bumblebee` run (turns less than 3 min apart).
Run: uv run python scripts/latency_report.py            (all sessions)
     uv run python scripts/latency_report.py --last 1   (latest session only)
     uv run python scripts/latency_report.py --md       (markdown tables, for docs/analysis/)
"""

import argparse
import datetime as dt
import json
from pathlib import Path

LOG = Path("logs/turns.jsonl")
CUTOFFS = Path("logs/cutoffs.jsonl")  # cutoff_meter.py: you resumed < 1.5 s after a turn ended
STAGES = [
    "endpointing wait",
    "transcription",
    "turn detection",
    "LLM inference",
    "sentence aggregation",
    "speech synthesis",
]
STALL_SECS = 1.0  # turn detection above this = Smart Turn fell back to its silence timer
GAP_SECS = 180


def pct(xs: list[float], p: float) -> float:
    xs = sorted(xs)
    k = (len(xs) - 1) * p
    lo, hi = int(k), min(int(k) + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def stage(row: dict, name: str) -> float:
    return next((c["duration_secs"] for c in row["contributions"] if c["label"] == name), 0.0)


def sessions(rows: list[dict]) -> list[list[dict]]:
    """One list per run: by the logged run id, or (rows before Dec 4 03:10) by time gaps."""
    out: list[list[dict]] = []
    for r in rows:
        prev = out[-1][-1] if out else None
        same_run = prev is not None and (
            r["run"] == prev["run"]
            if "run" in r and "run" in prev
            else "run" not in r and "run" not in prev and r["ts"] - prev["ts"] < GAP_SECS
        )
        if same_run:
            out[-1].append(r)
        else:
            out.append([r])
    return out


def answered(r: dict) -> bool:
    """False for fallback turns (LLM errored or empty, D-016): no LLM stage, not V2V."""
    return any(c["label"] == "LLM inference" for c in r["contributions"])


def report(rs: list[dict], md: bool) -> str:
    start = dt.datetime.fromtimestamp(rs[0]["ts"]).strftime("%Y-%m-%d %H:%M")
    fallbacks = sum(not answered(r) for r in rs)
    rs = [r for r in rs if answered(r)] or rs
    prov = rs[-1].get("providers", "providers not logged (before Dec 4 00:25)")
    stalls = sum(stage(r, "turn detection") > STALL_SECS for r in rs)
    clean = [r["total_secs"] for r in rs if stage(r, "turn detection") <= STALL_SECS]
    lines = []
    if md:
        lines += [
            f"**{start}** · {len(rs)} turns · {prov}",
            "",
            "| Stage | p50 ms | p95 ms | max ms |",
            "|---|---|---|---|",
        ]
    else:
        lines += [f"\n{start}  n={len(rs)}  {prov}"]
    for name in STAGES + ["TOTAL"]:
        xs = [r["total_secs"] if name == "TOTAL" else stage(r, name) for r in rs]
        p50, p95, mx = (pct(xs, 0.5) * 1000, pct(xs, 0.95) * 1000, max(xs) * 1000)
        if md:
            b = "**" if name == "TOTAL" else ""
            lines.append(f"| {b}{name}{b} | {b}{p50:.0f}{b} | {b}{p95:.0f}{b} | {mx:.0f} |")
        else:
            lines.append(f"  {name:21} p50 {p50:6.0f}   p95 {p95:6.0f}   max {mx:6.0f} ms")
    tail = f"Smart Turn fallback stalls: {stalls}/{len(rs)}"
    if fallbacks:
        tail += f" · {fallbacks} fallback turn(s) without an LLM answer excluded"
    if clean:
        c50, c95 = pct(clean, 0.5) * 1000, pct(clean, 0.95) * 1000
        tail += f" · without stalls: p50 {c50:.0f} ms, p95 {c95:.0f} ms"
    run = rs[-1].get("run")
    if run and CUTOFFS.exists():  # logged from Dec 6 on
        cut = [r for r in map(json.loads, CUTOFFS.open()) if r.get("run") == run]
        loud = sum(r.get("bot_spoke", True) for r in cut)
        tail += (
            f" · likely cut-offs (resumed < 1.5 s after turn end): {len(cut)}/{len(rs)}"
            f", {loud} after the bot started talking"
        )
    lines.append(("\n" if md else "  ") + tail)
    return "\n".join(lines)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--last", type=int, default=0)
    ap.add_argument("--md", action="store_true")
    a = ap.parse_args()
    rows = [json.loads(line) for line in LOG.open()]
    rows = [r for r in rows if r.get("measured_from") == "user_silence"]
    ss = sessions(rows)[-a.last :] if a.last else sessions(rows)
    print("\n\n".join(report(s, a.md) for s in ss))
