"""Live search: what leaves the Mac, what the model sees, and which turns get the tools."""

import asyncio
import json
from types import SimpleNamespace

import httpx
import pytest

from bumblebee.agent import executor as ex_mod
from bumblebee.agent.executor import Executor, Tool, live_tools
from bumblebee.agent.search import Search, age, looks_private, rupees, weather_line


@pytest.fixture(autouse=True)
def key(monkeypatch):
    monkeypatch.setenv("TAVILY_API_KEY", "tvly-test")


def search(handler, cfg=None):
    return Search(cfg, httpx.AsyncClient(transport=httpx.MockTransport(handler)))


@pytest.mark.parametrize("q, private", [
    ("current CEO of OpenAI", False), ("iPhone 18 price in India", False),
    ("India vs Australia 9 December 2026", False), ("Python 3.14.7 release notes", False),
    ("who is sehaj@example.com", True), ("call 98765 43210 owner", True),
    ("4111 1111 1111 1111", True), ("sk-abcDEF1234567890abcDEF1234", True),
    ("my password: hunter2", True), ("OTP 482913", True),
])  # fmt: skip
def test_private_queries_are_caught(q, private):
    assert looks_private(q) is private


def test_private_query_never_leaves():
    sent = []
    s = search(lambda r: sent.append(r) or httpx.Response(200, json={}))
    with pytest.raises(ValueError, match="private"):
        asyncio.run(s.query("mail of a@b.com"))
    assert not sent


def test_results_are_small_dated_and_carry_the_warning():
    def handler(req):
        body = json.loads(req.content)
        assert len(body["query"]) <= 200 and body["topic"] == "news"
        page = {"url": "https://www.x.com/a", "content": "y " * 5000}
        page["published_date"] = "Sat, 03 Jan 2026 08:00:00 GMT"
        undated = {"url": "https://z.in", "content": "BTC ₹44,67,321"}
        return httpx.Response(200, json={"results": [undated, page]})

    r = asyncio.run(search(handler).query("cricket " * 80, news=True))
    assert [p["site"] for p in r["pages"]] == ["x.com", "z.in"]
    assert r["pages"][0]["age"] != "unknown age" and r["pages"][1]["age"] == "unknown age"
    assert r["pages"][1]["text"] == "BTC ₹44.67 lakh"
    assert len(r["pages"][0]["text"]) <= 350 and "2" in r["today"] and "not sure" in r["note"]


def test_quota_used_up_is_said_plainly():
    with pytest.raises(RuntimeError, match="quota"):
        asyncio.run(search(lambda r: httpx.Response(432)).query("x"))


def test_weather_picks_the_big_city_and_speaks_a_fixed_line():
    def handler(req):
        if "geocoding" in req.url.host:
            return httpx.Response(200, json={"results": [
                {"name": "Delhi", "latitude": 1, "longitude": 1, "population": 900},
                {"name": "Delhi", "latitude": 28.6, "longitude": 77.2, "population": 10_000_000},
            ]})  # fmt: skip
        assert req.url.params["latitude"] == "28.6"
        return httpx.Response(200, json={
            "current": {"temperature_2m": 14.8, "weather_code": 0},
            "daily": {"temperature_2m_max": [23.5, 25.2], "temperature_2m_min": [13.4, 15.6],
                      "precipitation_probability_max": [0, 67], "weather_code": [3, 51]},
        })  # fmt: skip

    s = search(handler)
    now = weather_line(asyncio.run(s.weather("Delhi")))
    assert now == "Delhi में अभी 15 degree, आसमान साफ़। आज 13 से 24 degree।"
    kal = weather_line(asyncio.run(s.weather("Delhi", "tomorrow")))
    assert kal == "Delhi में कल 16 से 25 degree, बूँदाबाँदी, बारिश के chance 67 percent।"


LOOK, WEATHER, BOTH, NONE = {"look_up"}, {"weather"}, {"look_up", "weather"}, set()


@pytest.mark.parametrize("said, names, must", [
    ("आज Delhi का weather कैसा है?", WEATHER, True), ("कल बारिश होगी क्या?", WEATHER, True),
    ("OpenAI का CEO कौन है?", LOOK, True), ("latest Python version क्या है?", LOOK, True),
    ("dollar rate क्या है?", LOOK, True), ("आज की news बताओ", LOOK, True),
    ("ये price क्या लिखा है?", LOOK, False), ("interest rate क्या होता है?", LOOK, False),
    ("version control क्या है?", BOTH, False), ("LLM में temperature क्या है?", BOTH, False),
    ("भाई क्या हाल है?", NONE, False), ("explain करो", NONE, False),
    ("ये function generate कैसे करता है?", NONE, False),
])  # fmt: skip
def test_clear_live_questions_must_search(said, names, must):
    assert live_tools(said) == (names, must)


@pytest.mark.parametrize("said, asked, names, must", [
    ("Delhi", True, WEATHER, True), ("और कल?", False, WEATHER, True),
    ("अच्छा ठीक है", False, WEATHER, False), ("नहीं", True, WEATHER, False),
    ("और भाई तू बता क्या हाल है", False, WEATHER, False),
])  # fmt: skip
def test_follow_ups_to_a_live_question(said, asked, names, must):
    assert live_tools(said, ["Mumbai", "weather कैसा है?"], asked) == (names, must)


def test_the_gate_forces_the_tool_once_then_lets_it_answer(tmp_path):
    from pipecat.processors.aggregators.llm_context import NOT_GIVEN, LLMContext

    from bumblebee.agent.executor import ConfirmGate
    from bumblebee.agent.tools import default_tools

    def gate(tools, *msgs):
        ctx = LLMContext(list(msgs))
        g = ConfirmGate(Executor(tools, tmp_path / "a.jsonl", "t"))
        asyncio.run(g._decide(SimpleNamespace(context=ctx)))
        return {t.name for t in getattr(ctx.tools, "standard_tools", [])}, ctx.tool_choice

    def user(text):
        return {"role": "user", "content": text}

    every = [*default_tools(), *Search().tools()]
    ask = user("आज Delhi का weather बताना")
    forced = {"type": "function", "function": {"name": "weather"}}
    assert gate(every, ask) == (WEATHER, forced)
    ran = {"role": "tool", "tool_call_id": "1", "content": "{}"}
    assert gate(every, ask, ran) == (NONE, NOT_GIVEN)  # or it would search forever
    assert gate(every, user("क्या हाल है")) == (NONE, NOT_GIVEN)
    names, choice = gate(every, user("VS Code खोलो"))
    assert {"look_up", "open_app"} <= names and choice is NOT_GIVEN
    city = {"role": "assistant", "content": "कौन से शहर का?"}
    asked = user("weather कैसा है?\n\n<screen>Notes</screen>")
    assert gate(every, asked, city, user("Delhi")) == (WEATHER, forced)
    screen = user("ये क्या है?\n\n<screen>weather</screen>")  # the screen never unlocks a tool
    assert gate(every, screen, city, user("अच्छा")) == (NONE, NOT_GIVEN)
    assert gate(default_tools(), ask) == (NONE, NOT_GIVEN)  # no Tavily key


def test_unknown_or_tiny_place_is_not_guessed():
    s = search(lambda r: httpx.Response(200, json={"results": [{"name": "X", "population": 44}]}))
    assert weather_line(asyncio.run(s.weather("X"))) == "X नहीं मिला, कौन से शहर का?"
    assert weather_line(asyncio.run(s.weather(""))) == "कौन से शहर का?"


@pytest.mark.parametrize("secs, fillers", [(0.0, 0), (0.1, 1)])
def test_filler_only_when_slow_and_never_in_history(tmp_path, monkeypatch, secs, fillers):
    monkeypatch.setattr(ex_mod, "FILLER_SECS", 0.03)

    async def slow(args):
        await asyncio.sleep(secs)
        return {"pages": []}

    ex = Executor([Tool("look", "read", "", {}, slow, filler="एक सेकंड")], tmp_path / "a", "t")
    spoken, results, handlers = [], [], {}

    async def push(frame):
        spoken.append(frame)

    async def back(result, properties=None):
        results.append(result)

    llm = SimpleNamespace(
        register_function=lambda n, h, **k: handlers.update({n: h}), push_frame=push
    )
    ex.register(llm)
    p = SimpleNamespace(function_name="look", arguments={}, llm=llm, result_callback=back)
    asyncio.run(handlers["look"](p))
    assert len(spoken) == fillers and results[0]["status"] == "done"
    assert all(f.append_to_context is False for f in spoken)


def test_barge_in_cancels_the_search(tmp_path):
    async def slow(args):
        await asyncio.sleep(5)

    ex = Executor([Tool("look", "read", "", {}, slow, filler="x")], tmp_path / "a.jsonl", "t")
    handlers = {}

    async def push(frame):
        pass

    llm = SimpleNamespace(
        register_function=lambda n, h, **k: handlers.update({n: h}), push_frame=push
    )
    ex.register(llm)

    async def go():
        p = SimpleNamespace(function_name="look", arguments={}, llm=llm, result_callback=push)
        t = asyncio.create_task(handlers["look"](p))
        await asyncio.sleep(0.05)
        t.cancel()
        with pytest.raises(asyncio.CancelledError):
            await t
        await asyncio.sleep(0)

    asyncio.run(go())
    assert '"killed"' in (tmp_path / "a.jsonl").read_text()


@pytest.mark.parametrize("said, none", [
    ("weather कैसा है अभी?", True), ("आज मौसम कैसा है?", True), ("कल बारिश होगी क्या?", True),
    ("Delhi का weather", False), ("दिल्ली में मौसम कैसा है?", False),
])  # fmt: skip
def test_weather_with_no_city(said, none):
    from bumblebee.agent.executor import no_city

    assert no_city(said) is none


@pytest.mark.parametrize("text, said", [
    ("₹44,67,321 now", "₹44.67 lakh now"), ("INR 7,833,849", "₹78.34 lakh"),
    ("Rs. 12,345", "Rs. 12,345"), ("₹1.31 crore", "₹1.31 crore"), ("₹92.5 lakh", "₹92.5 lakh"),
    ("₹2,50,00,000.50", "₹2.50 crore"),
])  # fmt: skip
def test_rupees_are_written_the_way_they_are_said(text, said):
    assert rupees(text) == said


def test_age_is_worked_out_in_code():
    from datetime import datetime

    now = datetime(2026, 12, 10, 10, 0)
    assert age("Wed, 09 Dec 2026 08:00:00 GMT", now)[1] == "fresh"
    assert age("Tue, 03 Feb 2026 08:00:00 GMT", now)[1] == "10 months old"
    assert age(None, now)[1] == age("soon", now)[1] == "unknown age"
