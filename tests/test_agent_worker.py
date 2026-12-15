"""The agent loop with a scripted fake Gemini: delivery, the confirm gate, ask_user, cancel,
rate-limit fallback. No network; the scripts really run in the sandbox."""

import asyncio
import time
from types import SimpleNamespace

import pytest
from google.genai import types

from bumblebee.agent.executor import ConfirmGate, Executor, asks_status, is_stop, stops_agent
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
        await asyncio.sleep(0.5)
        task = w.jobs[0].task
        assert w.cancel() == "ठीक है, रोक दिया।"
        with pytest.raises(asyncio.CancelledError):
            await task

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


# ── several jobs at once (D-041) ─────────────────────────────────────────────────────────
class ManyJobs(FakeGemini):
    """One script per goal; every call takes `secs`, like the real model."""

    def __init__(self, scripts, secs=0.0):
        super().__init__([])
        self.scripts, self.secs, self.now, self.most = scripts, secs, 0, 0

    async def _gen(self, model, contents, config):
        goal = next(g for g in self.scripts if f": {g}\n" in contents[0].parts[0].text)
        self.now += 1
        self.most = max(self.most, self.now)
        try:
            await asyncio.sleep(self.secs)
        finally:
            self.now -= 1
        self.script = [self.scripts[goal].pop(0)]
        return await super()._gen(model, contents, config)


def done(say="हो गया।", **kw):
    return [call("finish", say=say, ok=True, **kw)]


async def until(check, secs=5.0):
    async with asyncio.timeout(secs):
        while not check():  # noqa: ASYNC110
            await asyncio.sleep(0.01)


async def user_says(ex, text):
    """One user turn through the real gate → the line it speaks itself ("" = the LLM answers)."""
    from pipecat.processors.aggregators.llm_context import LLMContext

    ctx = LLMContext([{"role": "user", "content": text}])
    return await ConfirmGate(ex)._decide(SimpleNamespace(context=ctx))


def test_jobs_overlap_and_the_rest_wait_in_line(setup):
    w = setup.make([], cfg={"max_parallel": 2})
    w._client = ManyJobs({g: [done(f"{g} हो गया।")] for g in ("a", "b", "c")}, secs=0.3)

    async def go():
        t = time.perf_counter()
        lines = [await w.start(g, [], g) for g in ("a", "b", "c")]
        assert "line में" in w.status_line() or not w.jobs[2].t0
        await until(lambda: not w.busy)
        return lines, time.perf_counter() - t

    (one, two, three), secs = asyncio.run(go())
    assert "कर रहा हूँ" in one and "साथ में" in two and "line में" in three
    assert w._client.most == 2  # never more than max_parallel
    assert 0.55 < secs < 0.85  # two rounds of 0.3 s, not three
    assert sorted(setup.said) == ["a हो गया।", "b हो गया।", "c हो गया।"]


def test_the_same_job_is_not_started_twice(setup):
    w = setup.make([])
    w._client = ManyJobs({"x": [done()]}, secs=0.1)

    async def go():
        await w.start("x", [], "Word file")
        assert "चल ही रहा है" in await w.start("x", [], "Word file")
        await until(lambda: not w.busy)

    asyncio.run(go())
    assert len(setup.said) == 1


def test_one_question_at_a_time_and_each_yes_reaches_its_own_job(setup):
    """Two jobs want the Trash, a third is done: nobody talks over an open question."""
    other = setup.src.with_name("other.txt")
    other.write_text("x")
    w = setup.make([])
    w._client = ManyJobs({
        "first": [[call("trash_files", paths=[str(setup.src)])], done("first ठीक।")],
        "second": [[call("trash_files", paths=[str(other)])], done("second ठीक।")],
        "third": [done("third ठीक।")],
    })  # fmt: skip

    async def go():
        await w.start("first", [str(setup.src)], "first")
        await w.start("second", [str(other)], "second")
        await w.start("third", [], "third")
        await until(lambda: setup.ex.pending)
        await asyncio.sleep(0.3)
        assert len(setup.said) == 1 and "report" in setup.said[0]
        await user_says(setup.ex, "हाँ")
        await until(lambda: setup.ex.pending)
        assert "other" in setup.ex.pending.ask
        await user_says(setup.ex, "नहीं")
        await until(lambda: not w.busy)

    asyncio.run(go())
    rows = [line for line in open(setup.tmp / "actions.jsonl")]
    confirmed = [line for line in rows if '"confirmed"' in line]
    declined = [line for line in rows if '"declined"' in line]
    assert len(confirmed) == 1 and "report.txt" in confirmed[0]
    assert len(declined) == 1 and "other.txt" in declined[0]


def test_stop_one_by_name_or_all(setup):
    w = setup.make([])
    w._client = ManyJobs({g: [done()] for g in ("a", "b", "c")}, secs=5)

    async def go():
        for g, label in (("a", "Word file"), ("b", "LinkedIn post"), ("c", "photos")):
            await w.start(g, [], label)
        await asyncio.sleep(0.05)
        assert "तीन काम" in await user_says(setup.ex, "कब तक होगा ये सब?")
        assert "LinkedIn post रोक" in await user_says(setup.ex, "वो LinkedIn वाला काम रोक दे")
        await until(lambda: len(w.jobs) == 2)
        assert [j.label for j in w.jobs] == ["Word file", "photos"]
        assert "सब रोक" in await user_says(setup.ex, "रुको")
        await until(lambda: not w.busy)

    asyncio.run(go())
    assert setup.said == []


def test_stopped_before_its_first_step_is_gone_too(setup):
    w = setup.make([])

    async def go():
        await w.start("x", [], "x")
        w.cancel()
        await until(lambda: not w.busy)

    asyncio.run(go())


def test_stopping_a_job_drops_its_open_question(setup):
    w = setup.make([])
    w._client = ManyJobs({"x": [[call("trash_files", paths=[str(setup.src)])], done()]})

    async def go():
        await w.start("x", [str(setup.src)], "x")
        await until(lambda: setup.ex.pending)
        assert "रोक दिया" in await user_says(setup.ex, "रुको")
        await until(lambda: not w.busy)
        assert setup.ex.pending is None
        await user_says(setup.ex, "हाँ")  # a late yes has nothing to run

    asyncio.run(go())
    assert '"confirmed"' not in (setup.tmp / "actions.jsonl").read_text()


def test_stop_words_while_a_question_is_open():
    agent = SimpleNamespace(names_a_job=lambda said: "linkedin" in said.lower())
    assert stops_agent("रुको", agent, asked=True) and stops_agent("बस", agent, asked=False)
    assert not stops_agent("बस पहली वाली", agent, asked=True)  # an answer
    assert stops_agent("वो LinkedIn वाला काम रोक दो यार", agent, asked=False)
    assert not stops_agent("LinkedIn पे क्या लिखूँ आज", agent, asked=False)


@pytest.mark.parametrize("text, is_it", [
    ("कब तक होगा?", True), ("उसका status क्या है?", True), ("Word file बन गई क्या?", True),
    ("कितना time लगेगा?", True), ("क्या हुआ?", True), ("OpenAI का latest update क्या है?", False),
    ("JavaScript में closure क्या होता है?", False),
])  # fmt: skip
def test_asks_status(text, is_it):
    assert asks_status(text) is is_it


# ── slow models (C-040) ──────────────────────────────────────────────────────────────────
class SlowGemini(FakeGemini):
    def __init__(self, script, secs):
        super().__init__(script)
        self.secs, self.cancelled = secs, []

    async def _gen(self, model, contents, config):
        self.models.append(model)
        try:
            await asyncio.sleep(self.secs.get(model, 0))
        except asyncio.CancelledError:
            self.cancelled.append(model)
            raise
        self.models.pop()
        return await super()._gen(model, contents, config)


def slow(setup, script, secs, **cfg):
    w = setup.make([], cfg={"model": "m1", "fallback_models": ["m2"], "slow_secs": 0.2, **cfg})
    w._client = SlowGemini(script, secs)
    return w


def test_a_slow_model_loses_to_the_next_one(setup):
    look = [call("run_shell", command="true", why="x")]
    w = slow(setup, [look, done()], {"m1": 5.0})
    t = time.perf_counter()
    s = asyncio.run(w.run("x", []))
    assert s["status"] == "done" and time.perf_counter() - t < 2
    assert w._client.cancelled == ["m1"]  # once: step 2 goes straight to m2
    assert 150 < s["wait_ms"] < 400


def test_a_slow_first_answer_still_counts(setup):
    w = slow(setup, [done()], {"m1": 0.4, "m2": 5.0})  # asked again, yet m1 wins
    s = asyncio.run(w.run("x", []))
    assert s["status"] == "done" and w._client.cancelled == ["m2"] and s["ms"] < 900


def test_every_model_slow_ends_at_the_time_limit(setup):
    w = slow(setup, [done()], {"m1": 9, "m2": 9}, task_secs=0.8)
    s = asyncio.run(w.run("x", [], "Word file"))
    assert s["status"] == "timeout" and sorted(w._client.cancelled) == ["m1", "m2"]
    assert setup.said == ["Word file में बहुत time लग गया, रोक दिया।"]
