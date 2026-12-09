"""The risk gate (CLAUDE.md: tests where a bug would be silent). Consequential actions must
never run without a clear spoken yes, and file tools only take pointed files."""

import asyncio
import json

import pytest

from bumblebee.agent.executor import Executor, Tool, is_yes
from bumblebee.agent.tools import resolve_app


def _ex(tmp_path, ran, dry_run=False, **kw):
    async def run(args):
        ran.append(args)
        return "ok"

    tools = [
        Tool("open_app", "reversible", "", {}, run),
        Tool("send", "consequential", "", {}, run, readback=lambda a: f"'{a['text']}' भेज दूँ?"),
        Tool("trash", "consequential", "", {}, run, readback=lambda a: "डाल दूँ?", files_arg="paths"),
    ]
    return Executor(tools, tmp_path / "actions.jsonl", "t", dry_run=dry_run, **kw)


@pytest.mark.parametrize("said", ["हाँ", "हाँ भेज दो।", "yes", "ok bhej do", "हां, कर दो", "बिल्कुल"])
def test_clear_yes(said):
    assert is_yes(said)


@pytest.mark.parametrize(
    "said",
    ["", "नहीं", "हाँ लेकिन रुको", "रुको", "हाँ? किसको?", "मत भेजो", "no wait",
     "हाँ हाँ वैसे एक बात बताओ ये message किसको जा रहा है", "क्या?", "hmm"],
)  # fmt: skip
def test_anything_else_is_no(said):
    assert not is_yes(said)


def test_reversible_runs_at_once(tmp_path):
    ran = []
    ex = _ex(tmp_path, ran)
    r = asyncio.run(ex.call("open_app", {"name": "Notes"}))
    assert r["status"] == "done" and ran == [{"name": "Notes"}]


def test_consequential_parks_and_runs_the_parked_args_on_yes(tmp_path):
    ran = []
    ex = _ex(tmp_path, ran)
    r = asyncio.run(ex.call("send", {"text": "kal milte hain"}))
    assert r["status"] == "needs_confirmation" and "kal milte hain" in r["say_exactly"]
    assert ran == []  # nothing ran on the model's say-so
    note = asyncio.run(ex.decide("हाँ भेज दो"))
    assert ran == [{"text": "kal milte hain"}] and note.startswith("Done")
    events = [json.loads(line)["event"] for line in (tmp_path / "actions.jsonl").open()]
    assert events == ["proposed", "confirmed", "done"]


def test_no_or_timeout_runs_nothing(tmp_path):
    ran = []
    ex = _ex(tmp_path, ran)
    asyncio.run(ex.call("send", {"text": "x"}))
    assert "nothing was done" in asyncio.run(ex.decide("हाँ लेकिन रुको"))
    ex = _ex(tmp_path, ran, confirm_secs=0.0)
    asyncio.run(ex.call("send", {"text": "x"}))
    assert "timed out" in asyncio.run(ex.decide("हाँ"))
    assert ran == [] and ex.pending is None


def test_dry_run_logs_but_does_not_act(tmp_path):
    ran = []
    ex = _ex(tmp_path, ran, dry_run=True)
    asyncio.run(ex.call("send", {"text": "x"}))
    assert "dry run" in asyncio.run(ex.decide("हाँ"))
    assert ran == []


def test_file_tools_take_only_pointed_files(tmp_path):
    ran = []
    ex = _ex(tmp_path, ran)
    r = asyncio.run(ex.call("trash", {"paths": ["/Users/x/secret.txt"]}))
    assert r["status"] == "refused" and ex.pending is None
    ex.set_files(["/Users/x/a.pdf"])
    r = asyncio.run(ex.call("trash", {"paths": ["/Users/x/a.pdf", "/Users/x/b.pdf"]}))
    assert r["status"] == "refused"  # one invented path refuses the whole call
    r = asyncio.run(ex.call("trash", {"paths": ["/Users/x/a.pdf"]}))
    assert r["status"] == "needs_confirmation"


def test_step_limit(tmp_path):
    ran = []
    ex = _ex(tmp_path, ran, max_steps=2)
    for _ in range(3):
        r = asyncio.run(ex.call("open_app", {}))
    assert r["status"] == "refused" and "ask the user" in r["error"] and len(ran) == 2
    ex.new_turn()
    assert asyncio.run(ex.call("open_app", {}))["status"] == "done"


def test_barge_in_kills_and_logs(tmp_path):
    async def slow(args):
        await asyncio.sleep(5)

    ex = Executor([Tool("slow", "reversible", "", {}, slow)], tmp_path / "a.jsonl", "t")

    async def go():
        task = asyncio.create_task(ex.call("slow", {}))
        await asyncio.sleep(0.01)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    asyncio.run(go())
    assert '"killed"' in (tmp_path / "a.jsonl").read_text()


def test_resolve_app():
    apps = ["Visual Studio Code", "Google Chrome", "Notes", "Notion", "Terminal"]
    assert resolve_app("VS Code", apps) == "Visual Studio Code"
    assert resolve_app("chrome", apps) == "Google Chrome"
    assert resolve_app("notes", apps) == "Notes"
    assert resolve_app("terminl", apps) == "Terminal"
    assert resolve_app("photoshop", apps) is None


def test_tools_only_on_command_turns():
    from bumblebee.agent.executor import wants_action

    for said in ["VS Code खोलो", "github khol do", "pipecat google पे search करो", "ये file हटा दो"]:
        assert wants_action(said), said
    for said in ["और भाई क्या हाल है?", "ये function क्या करता है?", "explain करो"]:
        assert not wants_action(said), said


def test_malformed_tool_call_is_sampled_again():
    """Groq fails the stream mid-way on a tool call missing an argument (APIError); the
    wrapper re-requests once if nothing was streamed yet."""
    from types import SimpleNamespace

    import httpx
    import openai

    from bumblebee.providers import _retry_bad_tool_call

    def chunk(content):
        return SimpleNamespace(
            choices=[SimpleNamespace(delta=SimpleNamespace(content=content, tool_calls=None))]
        )

    class Stream:
        def __init__(self, chunks, fail=False, why="tool call validation failed: missing 'name'"):
            self.chunks, self.fail, self.closed, self.why = chunks, fail, False, why

        async def __aiter__(self):
            for c in self.chunks:
                yield c
            if self.fail:
                req = httpx.Request("POST", "https://x")
                raise openai.APIError(self.why, req, body=None)

        async def close(self):
            self.closed = True

    async def again():
        return Stream([chunk("ok")])

    async def collect(first):
        return [c.choices[0].delta.content async for c in _retry_bad_tool_call(first, again)]

    first = Stream([chunk(None)], fail=True)
    assert asyncio.run(collect(first)) == [None, "ok"] and first.closed
    # Groq's other wording for the same thing, on a forced call (Dec 10)
    first = Stream([chunk(None)], fail=True, why="Failed to call a function. Please adjust")
    assert asyncio.run(collect(first)) == [None, "ok"]
    with pytest.raises(openai.APIError):  # text already spoken: don't double it
        asyncio.run(collect(Stream([chunk("हाँ")], fail=True)))


def test_confirm_gate_runs_on_yes_and_attaches_tools_on_commands(tmp_path):
    from types import SimpleNamespace

    from pipecat.processors.aggregators.llm_context import LLMContext
    from pipecat.utils.types import NOT_GIVEN

    from bumblebee.agent.executor import ConfirmGate

    ran = []
    ex = _ex(tmp_path, ran)
    gate = ConfirmGate(ex)

    async def turn(said):
        ctx = LLMContext(
            messages=[{"role": "user", "content": f"{said}\n\n<screen>app: X</screen>"}]
        )
        frame = SimpleNamespace(context=ctx)
        ex.new_turn()
        # the part of process_frame that matters, without a running pipeline
        spoken.append(await gate._decide(frame))
        return ctx

    spoken = []
    asyncio.run(ex.call("send", {"text": "kal milte hain"}))
    ctx = asyncio.run(turn("हाँ भेज दो"))
    assert ran == [{"text": "kal milte hain"}]
    assert spoken == ["हो गया।"]  # spoken at once: the LLM doesn't run on a confirmed yes
    assert '<action>Done. Say exactly: "हो गया।"</action>' in ctx.get_messages()[-1]["content"]
    assert ctx.tools is not NOT_GIVEN  # "भेज" is a command word
    assert asyncio.run(turn("और क्या हाल है")).tools is NOT_GIVEN


def test_resolve_app_by_first_word():
    apps = ["Docker", "Visual Studio Code", "Notes"]
    assert resolve_app("Docker Desktop", apps) == "Docker"
    assert resolve_app("visual studio code", apps) == "Visual Studio Code"


def test_installed_apps_finds_apps_outside_applications():
    """VS Code lived in ~/Downloads; Spotlight finds bundles anywhere (live, this Mac)."""
    from bumblebee.agent.tools import installed_apps

    apps = installed_apps()
    assert "Calendar" in apps and "Finder" in apps


def test_badly_copied_paths_map_to_the_pointed_file(tmp_path):
    """Dec 8 15:22: the model sent "file:/.file/…" and dropped "id=": refused 3 times."""
    ran = []
    ex = _ex(tmp_path, ran)
    ex.set_files(["/Users/x/Downloads/testing-graph.webp"])
    for said in ["file:testing-graph.webp", "file:///Users/x/Downloads/testing-graph.webp"]:
        r = asyncio.run(ex.call("trash", {"paths": [said]}))
        assert r["status"] == "needs_confirmation"
        assert ex.pending.args["paths"] == ["/Users/x/Downloads/testing-graph.webp"]
    r = asyncio.run(ex.call("trash", {"paths": ["/Users/x/other.webp"]}))
    assert r["status"] == "refused" and "Nothing was done" in r["note"]


def test_same_name_in_two_folders_is_not_guessed(tmp_path):
    ex = _ex(tmp_path, [])
    ex.set_files(["/a/report.pdf", "/b/report.pdf"])
    assert asyncio.run(ex.call("trash", {"paths": ["report.pdf"]}))["status"] == "refused"


def test_finder_selection_counts_as_pointed(tmp_path):
    async def selected():
        return ["/Users/x/Downloads/testing-graph.webp"]

    ex = _ex(tmp_path, [], selected=selected)
    r = asyncio.run(ex.call("trash", {"paths": ["testing-graph.webp"]}))
    assert r["status"] == "needs_confirmation"


def test_file_reference_urls_resolve_to_real_paths(tmp_path, monkeypatch):
    """Finder's Recents view gives file:///.file/id=… URLs (live, this Mac)."""
    from Foundation import NSURL

    from bumblebee.context import pointing

    f = tmp_path / "testing graph.webp"
    f.write_bytes(b"x")
    ref = NSURL.fileURLWithPath_(str(f)).fileReferenceURL()
    assert "/.file/id=" in str(ref.absoluteString())
    monkeypatch.setattr(pointing, "_attr", lambda el, name: ref if name == "AXURL" else None)
    assert pointing._file(object()) == str(f.resolve())


def test_screenshot_names_match_despite_narrow_space_and_no_extension(tmp_path):
    """15:33: macOS names screenshots "… 3.24.14\u202fPM.png"; the model typed a plain space,
    then left off ".png". Both were refused."""
    ex = _ex(tmp_path, [])
    shot = "/Users/x/Desktop/Screenshot 2026-12-08 at 3.24.14\u202fPM.png"
    ex.set_files([shot])
    for said in ["/Users/x/Desktop/Screenshot 2026-12-08 at 3.24.14 PM.png",
                 "Screenshot 2026-12-08 at 3.24.14 PM"]:  # fmt: skip
        assert asyncio.run(ex.call("trash", {"paths": [said]}))["status"] == "needs_confirmation"
        assert ex.pending.args["paths"] == [shot]


def test_no_paths_takes_the_finder_selection_first(tmp_path):
    async def selected():
        return ["/Users/x/b.png"]

    ex = _ex(tmp_path, [], selected=selected)
    ex.set_files(["/Users/x/a.png"])  # hovered, but b is what was selected
    assert asyncio.run(ex.call("trash", {}))["status"] == "needs_confirmation"
    assert ex.pending.args["paths"] == ["/Users/x/b.png"]
    ex2 = _ex(tmp_path, [])
    ex2.set_files([])
    r = asyncio.run(ex2.call("trash", {}))
    assert r["status"] == "refused" and "select" in r["error"]


def test_dry_run_note_says_test_mode_not_done(tmp_path):
    """15:33: the raw note "Done: (dry run) would trash_files" was read aloud, and the model
    later called the dry run "no permission"."""
    ex = _ex(tmp_path, [], dry_run=True)
    ex.set_files(["/Users/x/a.png"])
    asyncio.run(ex.call("trash", {"paths": ["/Users/x/a.png"]}))
    note = asyncio.run(ex.decide("हाँ डाल दो"))
    assert "Test mode" in note and "Say exactly" in note and "trash" not in note


def test_fixed_outcomes_are_spoken_without_a_second_llm_call(tmp_path):
    """15:47: tool turns took ≈ 2.2 s p50, two LLM calls in series. A reversible tool with a
    fixed outcome, or a readback, is spoken by the handler and the LLM isn't run again."""
    from types import SimpleNamespace

    from pipecat.frames.frames import TTSSpeakFrame

    async def run(args):
        return "opened Notes"

    ex = Executor(
        [
            Tool("open_app", "reversible", "", {}, run, said_done=lambda a, r: "Notes खोल दिया।"),
            Tool("trash", "consequential", "", {}, run, readback=lambda a: "डाल दूँ?",
                 files_arg="paths"),
        ],
        tmp_path / "a.jsonl",
    )  # fmt: skip
    handlers, pushed, results = {}, [], []
    llm = SimpleNamespace(
        register_function=lambda name, h, **kw: handlers.__setitem__(name, h),
        push_frame=lambda f: _append(pushed, f),
    )
    ex.register(llm)

    async def cb(result, properties=None):
        results.append((result, properties))

    def params(name, args):
        return SimpleNamespace(function_name=name, arguments=args, llm=llm, result_callback=cb)

    asyncio.run(handlers["open_app"](params("open_app", {"name": "notes"})))
    assert [f.text for f in pushed if isinstance(f, TTSSpeakFrame)] == ["Notes खोल दिया।"]
    assert results[-1][1].run_llm is False and "say" not in results[-1][0]
    ex.set_files(["/x/a.png"])
    asyncio.run(handlers["trash"](params("trash", {})))
    assert pushed[-1].text == "डाल दूँ?" and results[-1][1].run_llm is False
    asyncio.run(handlers["trash"](params("trash", {"paths": ["/x/other.png"]})))
    assert results[-1][1] is None  # refused: the LLM explains it


async def _append(lst, f):
    lst.append(f)


def test_clear_answer():
    from bumblebee.agent.executor import is_clear_answer

    assert is_clear_answer("हां हां हां डाल दो।") and is_clear_answer("नहीं।")
    assert not is_clear_answer("नहीं, पहले VS Code खोलो और फिर बताओ")


def test_danda_is_not_part_of_the_word():
    """Sarvam ends sentences with "।": "हाँ।" must be a yes, "नहीं।" a no."""
    assert is_yes("हाँ।") and is_yes("ठीक है।") and not is_yes("नहीं।")
