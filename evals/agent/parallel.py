"""Three jobs on one worker, as you'd start them by voice: one after another, then together.
`uv run python -m evals.agent.parallel`. Made-up files only."""

# ruff: noqa: ASYNC110, ASYNC240  (an offline eval harness, not the voice hot path)
import asyncio
import tempfile
import time
from pathlib import Path

from bumblebee.agent.executor import Executor
from bumblebee.agent.tools import default_tools
from bumblebee.agent.worker import AgentWorker
from bumblebee.config import load_config
from evals.agent.goals import photo, text_pdf

HERE = Path(__file__).parent


def jobs(d: Path) -> list[tuple[str, list[str], str, str]]:
    text_pdf(d / "resume.pdf", "Asha Rao\nBackend intern, Acme Corp\n")
    photo(1200, 900).save(d / "cat.png")
    (d / "sales.csv").write_text("item,amount\nA,120\nB,80\nC,50\n")
    return [
        ("Convert this PDF to a Word document (.docx)", [str(d / "resume.pdf")], "Word file",
         "resume.docx"),
        ("Convert this PNG to a JPG", [str(d / "cat.png")], "photo", "cat.jpg"),
        ("Tell me the total of the amount column in this CSV", [str(d / "sales.csv")], "CSV", ""),
    ]  # fmt: skip


async def go(together: bool) -> float:
    d = Path(tempfile.mkdtemp(prefix="bb-parallel-")).resolve()
    said = []

    async def speak(line):
        said.append(line)

    ex = Executor(default_tools(), d / "actions.jsonl", "parallel", dry_run=True)
    w = AgentWorker(ex, load_config()["agent"]["worker"], HERE / "results" / "agent-steps.jsonl",
                    "parallel", jobs_root=d / "jobs", speak=speak, downloads=d)  # fmt: skip
    t = time.perf_counter()
    todo = jobs(d)
    for goal, files, label, _ in todo:
        print("  bot:", await w.start(goal, files, label))
        while w.busy and not together:
            await asyncio.sleep(0.05)
    print("  asked कब तक:", w.status_line() or "(nothing running)")
    while w.busy:
        await asyncio.sleep(0.05)
    secs = time.perf_counter() - t
    files_ok = all((d / out).exists() for *_, out in todo if out)
    ok = files_ok and any("250" in s or "ढाई सौ" in s for s in said)
    print(f"{'together' if together else 'one by one'}: {secs:.1f} s, "
          f"{'all 3 right' if ok else 'FAILED'}")  # fmt: skip
    for s in said:
        print("  ", s)
    return secs


async def main():
    await go(False)
    await asyncio.sleep(60)  # a fresh minute of Gemini's per-minute limit for each side
    await go(True)


if __name__ == "__main__":
    asyncio.run(main())
