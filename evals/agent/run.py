# ruff: noqa: ASYNC240  (an offline eval harness, not the voice hot path)
"""Run the agent eval set against the real model: `uv run python -m evals.agent.run [--runs 3]
[--only pdf_compress,zip]`. Writes evals/agent/results/<stamp>.jsonl and prints a table."""

import argparse
import asyncio
import json
import statistics
import tempfile
import time
from pathlib import Path

from bumblebee.agent.executor import Executor
from bumblebee.agent.tools import default_tools
from bumblebee.agent.worker import AgentWorker
from bumblebee.config import load_config
from evals.agent.goals import GOALS, Run

HERE = Path(__file__).parent


async def one(gid, text, setup, check, cfg, stamp):
    d = Path(tempfile.mkdtemp(prefix=f"bb-eval-{gid}-")).resolve()
    inputs = setup(d)
    log = d.parent / f"{d.name}-actions.jsonl"
    ex = Executor(default_tools(), log, stamp, dry_run=True)  # trash never runs in evals
    notes, clip = [], []

    async def note(title, body):
        notes.append((title, body))
        return f"note '{title}' saved"

    async def copy(t):
        clip.append(t)
        return f"copied {len(t)} chars"

    async def speak(line):
        if ex.pending is not None:  # a readback: the eval always says no
            await ex.decide("नहीं")

    w = AgentWorker(ex, cfg, HERE / "results" / "agent-steps.jsonl", stamp,
                    jobs_root=d.parent / f"{d.name}-jobs", speak=speak,
                    effects={"new_note": note, "copy_to_clipboard": copy},
                    downloads=d)  # fmt: skip
    s = await w.run(text, [str(p) for p in inputs])
    actions = [json.loads(line) for line in log.open()] if log.exists() else []
    try:
        ok, why = check(Run(d, s, notes, clip, actions), d)
    except Exception as e:
        ok, why = False, f"check crashed: {e}"
    return {"goal": gid, "ok": bool(ok), "why": why, "status": s["status"], "ms": s["ms"],
            "wait_ms": s.get("wait_ms", 0), "steps": s["steps"], "tokens": s["tokens"],
            "said": s.get("said", ""),
            "folder": str(d)}  # fmt: skip


def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, round(q * (len(xs) - 1)))] if xs else 0


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--only", default="")
    ap.add_argument("--model", default="", help="use only this model (no fallbacks)")
    a = ap.parse_args()
    cfg = load_config()["agent"]["worker"]
    if a.model:
        cfg = cfg | {"model": a.model, "fallback_models": []}
    only = set(filter(None, a.only.split(",")))
    stamp = time.strftime("%Y-%m-%dT%H%M%S")
    (HERE / "results").mkdir(exist_ok=True)
    out = HERE / "results" / f"{stamp}.jsonl"
    rows = []
    for r in range(a.runs):
        for gid, text, setup, check in GOALS:
            if only and gid not in only:
                continue
            row = await one(gid, text, setup, check, cfg, stamp) | {"run": r + 1}
            rows.append(row)
            with out.open("a") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
            mark = "✅" if row["ok"] else "❌"
            work = (row["ms"] - row["wait_ms"]) / 1000
            print(f"{mark} {gid:20} {row['ms'] / 1000:5.1f} s (work {work:4.1f}) "
                  f"{row['steps']:2} steps  "
                  f"{row['tokens']:6} tok  {row['why']}  | {row['said']}", flush=True)  # fmt: skip
    print("\n| goal | ok | p50 s | work p50 s | steps | tokens |\n|---|---|---|---|---|---|")
    for gid, *_ in GOALS:
        g = [x for x in rows if x["goal"] == gid]
        if g:
            ok = sum(x["ok"] for x in g)
            work = statistics.median(x["ms"] - x["wait_ms"] for x in g) / 1000
            print(f"| {gid} | {ok}/{len(g)} | {statistics.median(x['ms'] for x in g) / 1000:.1f} "
                  f"| {work:.1f} "
                  f"| {statistics.median(x['steps'] for x in g)} "
                  f"| {statistics.median(x['tokens'] for x in g):.0f} |")  # fmt: skip
    ms = [x["ms"] for x in rows]
    wk = [x["ms"] - x["wait_ms"] for x in rows]
    passed = sum(x["ok"] for x in rows)
    print(f"\n**{passed}/{len(rows)} passed** · time p50 {pct(ms, 0.5) / 1000:.1f} s · "
          f"p95 {pct(ms, 0.95) / 1000:.1f} s · work (minus rate-limit waits) p50 "
          f"{pct(wk, 0.5) / 1000:.1f} s · p95 {pct(wk, 0.95) / 1000:.1f} s · {out}")  # fmt: skip


if __name__ == "__main__":
    asyncio.run(main())
