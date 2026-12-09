"""The agent loop with a scripted fake Gemini: delivery, the confirm gate, ask_user, cancel,
rate-limit fallback. No network; the scripts really run in the sandbox."""

import asyncio
from types import SimpleNamespace

import pytest
from google.genai import types

from bumblebee.agent.executor import Executor, is_stop
from bumblebee.agent.tools import default_tools
from bumblebee.agent.worker import AgentWorker, deliver


def call(name, **args):
    return types.FunctionCall(name=name, args=args, id=f"c-{name}")


class FakeGemini:
    """Plays back one list of function calls per model request; records what it was sent."""

    def __init__(self, script, fail=None):
        self.script, self.sent, self.models, self.fail = list(script), [], [], fail or {}
        self.aio = SimpleNamespace(models=SimpleNamespace(generate_content=self._gen))

    async def _gen(self, model, contents, config):
        self.models.append(model)
        if self.fail.get(model):
            self.fail[model] -= 1
            raise _ApiError(429, "Please retry in 1.0s.")
        self.sent.append(list(contents))
        calls = self.script.pop(0)
        content = types.Content(role="model", parts=[types.Part(function_call=c) for c in calls])
        return SimpleNamespace(
            candidates=[SimpleNamespace(content=content)],
            function_calls=calls,
            usage_metadata=SimpleNamespace(total_token_count=100),
            text=None,
        )


class _ApiError(Exception):
    def __init__(self, code, msg):
        super().__init__(msg)
        self.code = code


def last_response(fake):
    """The function_response the worker sent back in the latest request."""
    return fake.sent[-1][-1].parts[0].function_response.response


@pytest.fixture
def setup(tmp_path):
    src = tmp_path / "files" / "report.txt"
    src.parent.mkdir()
    src.write_text("hello")
    ex = Executor(default_tools(), tmp_path / "actions.jsonl", "t", dry_run=True)
    said = []

    async def speak(line):
        said.append(line)

    def make(script, cfg=None, fail=None):
        w = AgentWorker(ex, {"max_steps": 6, **(cfg or {})}, tmp_path / "agent.jsonl", "t",
                        jobs_root=tmp_path / "jobs", speak=speak)  # fmt: skip
        w._client = FakeGemini(script, fail)
        ex.agent = w
        return w

    return SimpleNamespace(src=src, ex=ex, said=said, make=make, tmp=tmp_path)


def test_runs_a_script_and_delivers_only_named_results(setup):
    code = (
        f"open('out/report-upper.txt','w').write(open({str(setup.src)!r}).read().upper())\n"
        "open('out/scratch.txt','w').write('x')"
    )
    w = setup.make([
        [call("run_python", code=code, why="upper")],
        [call("finish", say="हो गया।", ok=True, results=["report-upper.txt", "../../evil"])],
    ])  # fmt: skip
    s = asyncio.run(w.run("make it uppercase", [str(setup.src)]))
    assert s["status"] == "done"
    assert setup.said == ["हो गया, 'report-upper' नाम से, उसी folder में।"]
    out = setup.src.parent / "report-upper.txt"
    assert out.read_text() == "HELLO" and setup.src.read_text() == "hello"
    assert s["delivered"] == [str(out)]
    assert not (setup.src.parent / "scratch.txt").exists()
    assert last_response(w._client)["exit_code"] == 0


def test_never_overwrites_on_delivery(tmp_path):
    out, dest = tmp_path / "out", tmp_path / "dest"
    out.mkdir(), dest.mkdir()
    (dest / "a.pdf").write_text("old")
    (out / "a.pdf").write_text("new")
    moved = deliver(out, ["a.pdf"], [dest / "x.pdf"])
    assert moved == [dest / "a 2.pdf"] and (dest / "a.pdf").read_text() == "old"


@pytest.mark.parametrize("answer, word", [("हाँ", "confirmed"), ("नहीं", "did not confirm")])
def test_trash_goes_through_the_spoken_gate(setup, answer, word):
    w = setup.make([
        [call("trash_files", paths=[str(setup.src)])],
        [call("finish", say="ठीक है।", ok=True)],
    ])  # fmt: skip

    async def go():
        task = asyncio.create_task(w.run("delete it", [str(setup.src)]))
        while setup.ex.pending is None:  # noqa: ASYNC110
            await asyncio.sleep(0.01)
        assert "Trash" in setup.said[-1]  # the readback was spoken
        await setup.ex.decide(answer)  # what ConfirmGate does with the user's next turn
        return await task

    asyncio.run(go())
    assert word in last_response(w._client)["outcome"]
    assert setup.src.exists()  # dry run: never really trashed in tests


def test_trash_outside_the_jobs_files_is_refused(setup, tmp_path):
    other = tmp_path / "other.txt"
    other.write_text("keep")
    w = setup.make([
        [call("trash_files", paths=[str(other)])],
        [call("finish", say="नहीं हुआ।", ok=False)],
    ])  # fmt: skip
    asyncio.run(w.run("delete", [str(setup.src)]))
    assert last_response(w._client)["status"] == "refused" and setup.ex.pending is None


def test_ask_user_gets_the_next_words(setup):
    w = setup.make([
        [call("ask_user", question="कितना छोटा?")],
        [call("finish", say="ठीक है।", ok=True)],
    ])  # fmt: skip

    async def go():
        task = asyncio.create_task(w.run("compress", []))
        while setup.ex.question is None:  # noqa: ASYNC110
            await asyncio.sleep(0.01)
        setup.ex.question.set_result("आधा")  # what ConfirmGate does
        return await task

    asyncio.run(go())
    assert last_response(w._client)["answer"] == "आधा" and setup.said[0] == "कितना छोटा?"


def test_ruko_cancels_and_kills_the_script(setup):
    w = setup.make([[call("run_shell", command="sleep 30", why="slow")]])

    async def go():
        assert "कर रहा हूँ" in await w.start("slow thing", [])
        assert "पहले से" in await w.start("another", [])  # one task at a time
        await asyncio.sleep(0.5)
        assert w.cancel()
        with pytest.raises(asyncio.CancelledError):
            await w._task

    asyncio.run(go())
    assert w.last["status"] == "cancelled" and not w.busy


def test_rate_limited_model_falls_back(setup):
    w = setup.make(
        [[call("finish", say="हो गया।", ok=True)]],
        cfg={"model": "m1", "fallback_models": ["m2"]},
        fail={"m1": 1},
    )
    s = asyncio.run(w.run("x", []))
    assert s["status"] == "done" and w._client.models == ["m1", "m2"]
    assert w._cool["m1"] > 0


def test_step_limit(setup):
    w = setup.make([[call("run_shell", command="true", why="x")]] * 3, cfg={"max_steps": 3})
    s = asyncio.run(w.run("loop forever", []))
    assert s["status"] == "gave_up" and s["steps"] == 3


@pytest.mark.parametrize("text, stop", [
    ("रुको", True), ("ruko ruko", True), ("stop it", True), ("बस करो", True),
    ("रुको मैं सोच रहा हूँ कि आज शाम को क्या करें", False), ("compress karo", False),
])  # fmt: skip
def test_is_stop(text, stop):
    assert is_stop(text) is stop


def test_a_no_is_final_for_the_task(setup):
    w = setup.make([
        [call("trash_files", paths=[str(setup.src)])],
        [call("trash_files", paths=[str(setup.src)])],
        [call("finish", say="ठीक है।", ok=True)],
    ])  # fmt: skip

    async def go():
        task = asyncio.create_task(w.run("delete it", [str(setup.src)]))
        while setup.ex.pending is None:  # noqa: ASYNC110
            await asyncio.sleep(0.01)
        await setup.ex.decide("नहीं")
        return await task

    asyncio.run(go())
    assert "do not ask again" in last_response(w._client)["outcome"]
    asks = [line for line in setup.said if "Trash" in line]
    assert len(asks) == 1
