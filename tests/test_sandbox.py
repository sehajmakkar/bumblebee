"""The sandbox is the safety floor under agent-written code: test what the OS blocks."""

import asyncio
import os
import time

import pytest

from bumblebee.agent import sandbox
from bumblebee.config import ROOT


@pytest.fixture
def job(tmp_path):
    src = tmp_path / "chosen.txt"
    src.write_text("original")
    return sandbox.Job.create(tmp_path / "jobs", "j1", [src])


def run(coro):
    return asyncio.run(coro)


def test_reads_chosen_file_writes_out(job):
    src = job.inputs[0]
    code = f"open('out/copy.txt','w').write(open({str(src)!r}).read().upper())"
    r = run(sandbox.run_python(job, code, 1))
    assert r.code == 0, r.output
    assert (job.out / "copy.txt").read_text() == "ORIGINAL"


def test_original_is_read_only(job):
    src = job.inputs[0]
    r = run(sandbox.run_python(job, f"open({str(src)!r},'w').write('x')", 1))
    assert r.code != 0 and "Operation not permitted" in r.output
    r = run(sandbox.run_shell(job, f"rm {src}"))
    assert r.code != 0
    assert src.read_text() == "original"


def test_home_is_not_readable_or_writable(job):
    other = ROOT / "pyproject.toml"  # under ~, not chosen
    r = run(sandbox.run_shell(job, f"cat {other}"))
    assert r.code != 0 and "Operation not permitted" in r.output
    r = run(sandbox.run_shell(job, "echo x > ~/../../bb_sandbox_escape.txt; ls ~/../.."))
    assert not (ROOT.parent / "bb_sandbox_escape.txt").exists()


def test_no_network(job):
    code = "import urllib.request; urllib.request.urlopen('https://example.com', timeout=3)"
    r = run(sandbox.run_python(job, code, 1))
    assert r.code != 0


def test_no_secrets_in_env(job, monkeypatch):
    monkeypatch.setenv("GOOGLE_API_KEY", "secret-should-not-leak")
    r = run(sandbox.run_python(job, "import os; print(sorted(os.environ))", 1))
    assert "GOOGLE_API_KEY" not in r.output and "secret" not in r.output


def test_system_tools_and_pdfkit_work(job):
    r = run(sandbox.run_shell(job, "sips --help >/dev/null && echo ok"))
    assert "ok" in r.output, r.output
    r = run(sandbox.run_python(job, "from Quartz import PDFDocument; print('pdfkit ok')", 1))
    assert "pdfkit ok" in r.output, r.output


def test_timeout_kills_the_process_group(job):
    t0 = time.perf_counter()
    r = run(sandbox.run_shell(job, "sleep 30 & sleep 30", secs=0.5))
    assert r.timed_out and r.code is None
    assert time.perf_counter() - t0 < 3


def test_cancel_kills(job):
    async def go():
        t = asyncio.create_task(sandbox.run_shell(job, "echo $$ > tmp/pid; sleep 30"))
        await asyncio.sleep(0.5)
        t.cancel()
        with pytest.raises(asyncio.CancelledError):
            await t
        await asyncio.sleep(0.2)
        return int((job.dir / "tmp" / "pid").read_text())

    pid = run(go())
    with pytest.raises(ProcessLookupError):
        os.kill(pid, 0)


def test_output_is_trimmed_to_the_tail(job):
    r = run(sandbox.run_python(job, "print('a' * 5000); print('THE END')", 1))
    assert len(r.output) <= sandbox.OUTPUT_CHARS + 1 and "THE END" in r.output


def test_no_other_apps_clipboard_or_open(job):
    """C-038: a sandboxed script once wrote to the real clipboard; `open` and `osascript`
    would let it reach the network through Chrome or drive Mail without a confirm."""
    r = run(sandbox.run_shell(job, "echo leak | pbcopy && echo PBCOPY"))
    assert "PBCOPY" not in r.output
    r = run(sandbox.run_shell(job, "open -g https://example.com && echo OPENED"))
    assert "OPENED" not in r.output
    r = run(
        sandbox.run_shell(job, """osascript -e 'tell app "Finder" to count windows' && echo OSA""")
    )
    assert "OSA" not in r.output  # ("get name" alone is answered locally, no event sent)
    r = run(
        sandbox.run_python(
            job, "from AppKit import NSPasteboard\nprint('PB', NSPasteboard.generalPasteboard())", 1
        )
    )
    assert "PB None" in r.output, r.output


def test_pdf_filter_still_works(job):
    code = (
        "import Quartz\nfrom Quartz import PDFDocument\nfrom Foundation import NSURL\n"
        "d = PDFDocument.alloc().init()\n"
        "f = Quartz.QuartzFilter.quartzFilterWithURL_(NSURL.fileURLWithPath_("
        "'/System/Library/Filters/Reduce File Size.qfilter'))\n"
        "print('ok', f is not None)"
    )
    r = run(sandbox.run_python(job, code, 1))
    assert "ok True" in r.output, r.output
