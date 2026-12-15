"""The executor: the only code that acts on the Mac, and the gate in front of it (D-033).

The LLM proposes actions through tool calls; this module decides what happens:
- `read` / `reversible` tools run at once (open an app, open a URL);
- `consequential` tools (send, delete, buy, post…) are *parked* with their arguments frozen.
  The model gets back the readback to say ("2 files Trash में डाल दूँ?") and nothing runs.
  The user's next turn is judged by `is_yes` (code, not the model) in `ConfirmGate`, which
  runs the parked call on a clear yes and drops it on anything else, or after 20 s.
- File tools only accept paths the user pointed at or selected (`allowed_files`).
- Every step goes to `logs/actions.jsonl`. Barge-in cancels a running action (kill switch).
"""

import asyncio
import json
import re
import time
import unicodedata
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from pathlib import Path

from loguru import logger
from pipecat.frames.frames import Frame, LLMContextFrame, TTSSpeakFrame
from pipecat.processors.frame_processor import FrameDirection, FrameProcessor
from pipecat.utils.types import NOT_GIVEN

RISKS = ("read", "reversible", "consequential")

# A clear yes: short, has one of these, and nothing from NO_WORDS. Everything else is no.
YES_WORDS = {
    "हाँ", "हां", "हा", "haan", "han", "haa", "yes", "yeah", "yep", "yup", "sure", "ok", "okay",
    "ओके", "बिल्कुल", "ज़रूर", "जरूर", "theek", "ठीक",
}  # fmt: skip
YES_PHRASES = (
    "कर दो",
    "कर दीजिए",
    "भेज दो",
    "डाल दो",
    "हटा दो",
    "go ahead",
    "do it",
    "kar do",
    "bhej do",
)
NO_WORDS = {
    "नहीं", "नही", "ना", "मत", "रुको", "रुक", "ruko", "no", "nahi", "nahin", "mat", "stop", "wait",
    "cancel", "लेकिन", "पर", "but", "रहने", "rehne", "छोड़ो", "chhodo", "क्या", "kya", "कौन", "किसको",
}  # fmt: skip
MAX_YES_WORDS = 6
# Devanagari letters but not the danda (। U+0964, ॥ U+0965): Sarvam ends sentences with
# "।", and "हाँ।" counted as one word that isn't "हाँ" (a plain yes read as no).
_WORD = re.compile(r"[\wऀ-ॣ०-ॿ]+")

# Command words: only turns with one get the tool schemas (≈ 550 prompt tokens each request,
# +37 %; Groq's free tier counts every token). Stems, so "खोलो/खोल दो/khol do" all match.
ACTION_STEMS = (
    "खोल", "khol", "open", "search", "सर्च", "गूगल", "google", "ढूँढ", "ढूंढ", "dhoondh",
    "delete", "डिलीट", "हटा", "hata", "trash", "ट्रैश", "भेज", "bhej", "send", "launch",
    "चालू", "chalu", "start", "merge", "मर्ज", "जोड़", "combine",
    "zip", "move", "मूव", "reminder", "रिमाइंडर", "याद दिला", "yaad dila",
    "बंद", "band kar", "close", "quit",
    # do_task (M1): verbs for any other job
    "compress", "कंप्रेस", "convert", "कन्वर्ट", "resize", "रीसाइज़", "छोटा कर", "chhota kar",
    "split", "rotate", "extract", "rename", "draft", "ड्राफ्ट", "लिख", "likh", "बना", "bana",
    "post", "पोस्ट", "email", "ईमेल", "pdf", "photo", "फोटो", "image",
)  # fmt: skip


HARD_STOP = {"रुको", "रुक", "रोको", "रोक", "ruko", "ruk", "roko", "rok", "stop", "cancel", "कैंसल"}
STOP_WORDS = HARD_STOP | {"रहने", "rehne", "बस", "bas"}


def is_stop(text: str) -> bool:
    """A short stop command while a background task runs ("ruko", "stop it", "रहने दो")."""
    words = _WORD.findall(text.strip().lower())
    return 0 < len(words) <= 4 and any(w in STOP_WORDS for w in words)


_STATUS = re.compile(
    r"कब\s?तक|kab\s?tak|कहाँ तक|कहां तक|status|स्टेटस|progress|प्रोग्रेस|update|अपडेट|"
    r"कितना (?:time|टाइम|समय|और)|कितनी देर|(?:हो गया|हो गई|हुआ|हुई|बना|बनी|बन गया|बन गई) क्या"
)


def asks_status(text: str) -> bool:
    """ "कब तक होगा?", "उसका क्या update है?" while jobs run. Not "latest update of OpenAI"."""
    t = text.lower()
    words = _WORD.findall(t)
    short = len(words) <= 4 and "क्या हुआ" in t
    return len(words) <= 16 and bool(_STATUS.search(t) or short) and not live_tools(t)[0]


def stops_agent(text: str, agent, asked: bool) -> bool:
    """The kill switch for background jobs: "रुको", or a longer "LinkedIn वाला काम रोक दो".
    asked: a question is open, where "बस पहली वाली" is an answer, not a stop."""
    words = _WORD.findall(text.strip().lower())
    hard = any(w in HARD_STOP for w in words)
    if hard and len(words) <= 8 and agent.names_a_job(text):
        return True
    return is_stop(text) and (hard or not asked)


def is_clear_answer(text: str) -> bool:
    """A yes, or a short no ("नहीं", "मत करो"): either one ends the turn at once."""
    words = _WORD.findall(text.strip().lower())
    return is_yes(text) or (0 < len(words) <= 3 and any(w in NO_WORDS for w in words))


# Questions whose answer changes with time (D-040). Given the choice, the model skipped the tool
# on about half of these and invented news and prices (Dec 10), so clear ones *must* search:
# only the matching tool is offered, and tool_choice names it. Soft ones just offer it.
WEATHER_STEMS = ("weather", "मौसम", "mausam", "बारिश", "barish", "forecast")
FACT_STEMS = (
    "news", "न्यूज़", "खबर", "ख़बर", "khabar", "headline", "score", "स्कोर", "जीता", "जीती", "jeeta",
    "price", "प्राइस", "rate", "रेट", "stock", "latest", "लेटेस्ट", "ceo", "president",
    "prime minister", "प्रधानमंत्री", "मुख्यमंत्री", "राष्ट्रपति", "bitcoin", "पता कर", "pata kar",
    "look up",
)  # fmt: skip
SOFT_STEMS = (
    "temperature", "तापमान", "ठंड", "गर्मी", "match", "मैच", "भाव", "शेयर", "current", "करंट",
    "release", "version", "internet", "इंटरनेट", "online",
)  # fmt: skip
FILLER_SECS = 0.4  # a search takes ≈ 0.7 s, plus a second LLM call
LIVE_MEMORY = 3  # user turns a live question stays open for follow-ups ("और कल?")


def _any_stem(stems: tuple[str, ...]) -> re.Pattern:
    """English stems start a word ("rate", not "generate"); Hindi ones may sit anywhere."""
    return re.compile(
        "|".join(rf"\b{re.escape(s)}" if s.isascii() else re.escape(s) for s in stems)
    )


_WEATHER, _FACT, _SOFT = map(_any_stem, (WEATHER_STEMS, FACT_STEMS, SOFT_STEMS))
# "ये price क्या है?" is about the screen, "rate क्या होता है?" is a definition: don't force those
_NOT_LIVE = re.compile(
    r"(?:^|\s)(?:ये|यह|इस\S*|यहाँ|यहां|this|here|screen|स्क्रीन)(?=\s|$)|क्या होत[ाीे]|मतलब|meaning"
)
_FOLLOW_UP = re.compile(r"^(?:और|aur|and)\b|^और\s|(?:^|\s)(?:कल|आज|kal|tomorrow|today)(?=\W|$)")


def live_tools(said: str, before: list[str] = (), asked: bool = False) -> tuple[set[str], bool]:
    """(which live tools to offer, must the model call one).

    before: what the user said in earlier turns, newest first. asked: the bot's last line was
    a question ("कौन से शहर का?"), so a short answer carries on that live question."""
    t = said.lower().strip()
    weather, fact = bool(_WEATHER.search(t)), bool(_FACT.search(t))
    if weather or fact:
        return {"weather"} if weather else {"look_up"}, not _NOT_LIVE.search(t)
    if _SOFT.search(t):
        return {"look_up", "weather"}, False
    for earlier in before[:LIVE_MEMORY]:
        names, _ = live_tools(earlier)
        if names:
            short = len(t.split()) <= 4 and not is_clear_answer(t)
            return names, bool(short and (asked or _FOLLOW_UP.search(t)))
    return set(), False


# "आज weather कैसा है?": nothing in it can be a city, and the model would pick one itself
_NO_CITY = set(
    "weather मौसम mausam बारिश barish forecast आज अभी कल aaj abhi kal today tomorrow now का की के "
    "ka ki ke में mein कैसा कैसी kaisa है हैं hai होगा होगी hoga hogi रहेगा क्या kya बताओ बता बताना "
    "batao दो do ज़रा जरा zara बाहर bahar यार yaar भाई bhai the what is what's s how how's it will "
    "rain like outside and और भी तो to चेक check कर karo करो please मुझे bumblebee".split()
)


def no_city(text: str) -> bool:
    return all(w in _NO_CITY for w in _WORD.findall(text.lower()))


def user_text(msg) -> str:
    """What the user said in a message, without the <screen> block."""
    if not isinstance(msg, dict) or msg.get("role") != "user":
        return ""
    return str(msg.get("content", "")).split("\n\n<screen")[0]


def wants_action(text: str) -> bool:
    t = text.lower().replace("openai", "")  # a name, not "open"
    return any(s in t for s in ACTION_STEMS)


def is_yes(text: str) -> bool:
    """Strict, fail-closed: a false 'no' costs a repeat, a false 'yes' can send a message."""
    t = text.strip().lower()
    if not t or "?" in t:
        return False
    words = _WORD.findall(t)
    if not words or len(words) > MAX_YES_WORDS or any(w in NO_WORDS for w in words):
        return False
    return any(w in YES_WORDS for w in words) or any(p in t for p in YES_PHRASES)


@dataclass
class Tool:
    name: str
    risk: str  # read | reversible | consequential
    description: str
    params: dict  # JSON-schema properties
    run: Callable[[dict], Awaitable[str | dict]]  # → short result for the model
    required: list[str] = field(default_factory=list)
    readback: Callable[[dict], str] | None = None  # consequential: what to ask, in Hinglish
    files_arg: str = ""  # name of an argument that must hold only pointed/selected files
    # The line to say when it worked, from (args, result). With one, the reply is spoken at
    # once instead of by a second LLM call (≈ 0.4–1.0 s saved per action, Dec 8 15:47)
    said_done: Callable[[dict, str | dict], str] | None = None
    filler: str = ""  # said only if the tool is still running after FILLER_SECS

    def __post_init__(self):
        assert self.risk in RISKS, self.risk
        assert self.risk != "consequential" or self.readback, f"{self.name}: needs a readback"


@dataclass
class Pending:
    tool: Tool
    args: dict
    ask: str
    at: float
    done: asyncio.Future | None = None  # set by the background agent, which awaits the outcome


def _resolve(fut: asyncio.Future | None, outcome: str):
    if fut is not None and not fut.done():
        fut.set_result(outcome)


def _name_key(name: str) -> str:
    """NFKC folds macOS's narrow no-break space (U+202F, in screenshot names) to a space."""
    return " ".join(unicodedata.normalize("NFKC", name).casefold().split())


def _say(what: str, line: str) -> str:
    return f'{what} Say exactly: "{line}"'


class Executor:
    def __init__(
        self,
        tools: list[Tool],
        log_path: Path,
        run_id: str = "",
        dry_run: bool = False,
        confirm_secs: float = 20.0,
        max_steps: int = 6,
        selected: Callable[[], Awaitable[list[str]]] | None = None,
    ):
        self.tools = {t.name: t for t in tools}
        self._selected = selected  # files selected in Finder, read only when a file tool runs
        self._log_path = log_path
        self._run_id = run_id
        self.dry_run = dry_run
        self._confirm_secs = confirm_secs
        self._max_steps = max_steps
        self.allowed_files: list[str] = []  # set each turn by the screen injector
        self.pending: Pending | None = None
        self.say_now = ""  # set by decide(): a line to speak instead of running the LLM
        self._steps = 0  # tool calls since the user last spoke
        self.question: asyncio.Future | None = None  # the agent asked the user something
        self.agent = None  # the background worker (do_task), if any: "ruko" cancels it

    def new_turn(self):
        self._steps = 0

    def set_files(self, files: list[str]):
        """Files the user just pointed at: the only paths file tools accept."""
        self.allowed_files = files

    async def _allowed(self) -> list[str]:
        """Pointed files, plus what is selected in Finder (asked only when a file tool runs)."""
        sel = await self._selected() if self._selected else []
        return list(dict.fromkeys([*self.allowed_files, *sel]))

    @staticmethod
    def _match(path: str, allowed: list[str]) -> str | None:
        """The model copies paths badly (Dec 8: dropped "id=", added "file:", typed a plain
        space for macOS's narrow no-break space in "3.24.14 PM", left off ".png"): accept
        the exact path, or a name that matches exactly one allowed file. Never a new path."""
        p = str(path).strip().removeprefix("file://").removeprefix("file:").strip()
        if p in allowed:
            return p
        key = _name_key(Path(p).name)
        named = [a for a in allowed if key in (_name_key(Path(a).name), _name_key(Path(a).stem))]
        return named[0] if len(named) == 1 else None

    async def call(self, name: str, args: dict, allowed: list[str] | None = None) -> dict:
        """A tool call from the model. Never raises: errors go back to the model as text.
        `allowed`: the files a background job was given (instead of pointed/selected now)."""
        tool = self.tools.get(name)
        if tool is None:
            return self._log("refused", name, args, error="unknown tool")
        self._steps += 1
        if self._steps > self._max_steps:
            return self._log("refused", name, args, error="step limit: ask the user what to do")
        if tool.files_arg:
            given = args.get(tool.files_arg) or []
            if allowed is not None:
                paths = [self._match(p, allowed) for p in given] if given else list(allowed)
            elif given:
                allowed = await self._allowed()
                paths = [self._match(p, allowed) for p in given]
            else:  # no paths: what is selected in Finder, else what the user points at
                paths = (await self._selected() if self._selected else []) or self.allowed_files
                allowed = paths
            if not paths or None in paths:
                return self._log(
                    "refused", name, args, allowed=allowed,
                    error="no file selected or pointed at; nothing was done. Ask the user to "
                    "select the files in Finder and ask again",
                )  # fmt: skip
            args = {**args, tool.files_arg: paths}  # the real paths, frozen for the yes
        if tool.risk == "consequential":
            ask = tool.readback(args)
            if self.pending is not None:  # a new question replaces the old one: tell its job
                _resolve(self.pending.done, "the user asked for something else: nothing was done")
            self.pending = Pending(tool, dict(args), ask, time.monotonic())
            self._log("proposed", name, args, ask=ask)
            return {
                "status": "needs_confirmation",
                "say": ask,  # spoken by the handler directly, no second LLM call
                "say_exactly": ask,
                "note": "Nothing was done. Ask this and stop; the app runs it only on a yes.",
            }
        return await self._run(tool, args)

    async def decide(self, said: str) -> str:
        """The user's turn after a readback: run the parked action on a clear yes. Returns a
        note for the model ("" if nothing was parked)."""
        p, self.pending = self.pending, None
        self.say_now = ""
        if p is None:
            return ""
        # Each note ends with the exact line to say: the 15:33 run spoke the raw note
        # ("Done: (dry run) would trash_files") and later called the dry run "no permission".
        if time.monotonic() - p.at > self._confirm_secs:
            self._log("expired", p.tool.name, p.args)
            _resolve(p.done, "no answer in time: nothing was done")
            return _say(
                "The request timed out; nothing was done.",
                "वो request पुरानी हो गई, कुछ नहीं किया। फिर से बोलो।",
            )
        if not is_yes(said):
            self._log("declined", p.tool.name, p.args, said=said[:80])
            _resolve(p.done, f"the user did not confirm (said: {said[:80]!r}): nothing was done")
            return _say("Not confirmed, so nothing was done.", "ठीक है, नहीं किया।")
        self._log("confirmed", p.tool.name, p.args, said=said[:80])
        r = await self._run(p.tool, p.args)
        _resolve(
            p.done,
            f"confirmed by the user; {r.get('status')}: {r.get('result') or r.get('error', '')}",
        )
        if r.get("status") != "done":
            return f"Tried, but it failed: {r.get('error', '')}. Tell the user plainly in one line."
        if r.get("dry_run"):
            return _say(
                "Test mode (dry run): confirmed and logged, but nothing was really done.",
                "Test mode चालू है, इसलिए confirm हो गया पर असल में कुछ नहीं हुआ।",
            )  # fmt: skip
        result = str(r.get("result", ""))
        self.say_now = p.tool.said_done(p.args, result) if p.tool.said_done else "हो गया।"
        return _say("Done.", self.say_now)

    async def _run(self, tool: Tool, args: dict) -> dict:
        if self.dry_run and tool.risk == "consequential":
            r = self._log("done", tool.name, args, result=f"(dry run) would {tool.name}")
            return r | {"dry_run": True}
        t0 = time.perf_counter()
        try:
            result = await tool.run(args)
        except asyncio.CancelledError:  # barge-in / kill switch: log, then let it cancel
            self._log("killed", tool.name, args, ms=(time.perf_counter() - t0) * 1000)
            raise
        except Exception as e:
            return self._log("failed", tool.name, args, error=str(e)[:200])
        r = self._log("done", tool.name, args, result=result, ms=(time.perf_counter() - t0) * 1000)
        if tool.said_done and tool.risk != "consequential":  # consequential: said via decide()
            r["say"] = tool.said_done(args, result)
        return r

    def _log(self, event: str, name: str, args: dict, **extra) -> dict:
        row = {"run": self._run_id, "ts": time.time(), "event": event, "tool": name, "args": args}
        row |= {k: round(v, 1) if isinstance(v, float) else v for k, v in extra.items()}
        try:
            self._log_path.parent.mkdir(exist_ok=True)
            with self._log_path.open("a") as f:  # a few hundred bytes, once per action
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
        except OSError as e:
            logger.warning(f"🛠️ actions log failed: {e}")
        logger.info(f"🛠️ {event}: {name} {json.dumps(args, ensure_ascii=False)[:120]}")
        if event == "done":
            return {"status": "done", "result": extra.get("result", "")}
        if event in ("refused", "failed"):
            return {
                "status": event,
                "error": extra.get("error", ""),
                "note": "Nothing was done. Tell the user that plainly in one line.",
            }
        return {"status": event}

    def schemas(self, names: set[str] | None = None):
        """All tools, or only the named ones."""
        from pipecat.adapters.llm.schemas.function_schema import FunctionSchema
        from pipecat.adapters.llm.schemas.tools_schema import ToolsSchema

        return ToolsSchema(
            standard_tools=[
                FunctionSchema(
                    name=t.name,
                    description=t.description,
                    properties=t.params,
                    required=t.required,
                )
                for t in self.tools.values()
                if names is None or t.name in names
            ]
        )

    def register(self, llm):
        """One Pipecat handler per tool; interruption cancels it (the kill switch)."""

        from pipecat.frames.frames import FunctionCallResultProperties, TTSSpeakFrame

        async def handler(params):
            tool = self.tools.get(params.function_name)
            work = asyncio.create_task(
                self.call(params.function_name, dict(params.arguments or {}))
            )
            try:
                if tool and tool.filler:
                    done, _ = await asyncio.wait({work}, timeout=FILLER_SECS)
                    if not done:  # said, but not part of the answer: kept out of history
                        await params.llm.push_frame(
                            TTSSpeakFrame(tool.filler, append_to_context=False)
                        )
                result = await work
            finally:
                if not work.done():  # barge-in: the kill switch reaches the tool itself
                    work.cancel()
            say = result.pop("say", "")
            if not say:  # refused / failed: the model explains it
                await params.result_callback(result)
                return
            # A fixed outcome needs no second LLM call: speak the line now (it lands in the
            # context as the assistant's reply) and tell Pipecat not to run the LLM again.
            await params.llm.push_frame(TTSSpeakFrame(say))
            await params.result_callback(
                result, properties=FunctionCallResultProperties(run_llm=False)
            )

        for name in self.tools:
            llm.register_function(name, handler, cancel_on_interruption=True)


class ConfirmGate(FrameProcessor):
    """Before the LLM: if an action is parked, the user's words decide it, in code. The
    outcome is appended to their message as an <action> note for the reply."""

    def __init__(self, executor: Executor):
        super().__init__()
        self._ex = executor
        self._schemas = executor.schemas()

    async def process_frame(self, frame: Frame, direction: FrameDirection):
        await super().process_frame(frame, direction)
        if isinstance(frame, LLMContextFrame) and direction == FrameDirection.DOWNSTREAM:
            self._ex.new_turn()
            say = await self._decide(frame)
            if say:  # speak the outcome instead of running the LLM (≈ 0.5 s saved)
                await self.push_frame(TTSSpeakFrame(say), direction)
                return
        await self.push_frame(frame, direction)

    async def _decide(self, frame):
        msgs = frame.context.get_messages()
        last = msgs[-1] if msgs else None
        said = user_text(last)
        tools, names, must = NOT_GIVEN, set(), False
        if wants_action(said):
            tools = self._schemas
        elif said:
            before = [t for m in reversed(msgs[:-1]) if (t := user_text(m))]
            prev = msgs[-2] if len(msgs) > 1 and isinstance(msgs[-2], dict) else {}
            asked = prev.get("role") == "assistant" and "?" in str(prev.get("content") or "")[-3:]
            names, must = live_tools(said, before, asked)
            names &= self._ex.tools.keys()  # no Tavily key: no live tools
            must = must and bool(names)
            if names:
                tools = self._ex.schemas(names)
            if must and names == {"weather"} and no_city(said):
                earlier = any(_WEATHER.search(t.lower()) for t in before[:LIVE_MEMORY])
                if not earlier:
                    frame.context.set_tool_choice(NOT_GIVEN)
                    frame.context.set_tools(NOT_GIVEN)
                    return "कौन से शहर का?"
        # Not on the turn after the tool ran (said is empty there): that one must answer
        # Named, not "required": Groq garbled 1 in 8 of those calls, 0 in 8 named (Dec 10)
        one = {"type": "function", "function": {"name": min(names)}} if must else NOT_GIVEN
        frame.context.set_tool_choice(one)
        frame.context.set_tools(tools)
        q, agent = self._ex.question, self._ex.agent
        working = agent is not None and agent.busy
        asking = (q is not None and not q.done()) or self._ex.pending is not None
        if working and said and stops_agent(said, agent, asking):  # kill switch for do_task
            await self._ex.decide("नहीं")  # an open readback is a no
            return agent.cancel(said)
        if q is not None and not q.done() and said:  # the background agent asked: answer it
            q.set_result(said)
            return "ठीक है।"
        if self._ex.pending is not None and said:
            note = await self._ex.decide(said)
            if note:
                last = dict(last)
                last["content"] = f"{last['content']}\n\n<action>{note}</action>"
                frame.context.set_messages([*msgs[:-1], last])
            if self._ex.say_now:  # a clear yes and it worked: nothing for the LLM to add
                return self._ex.say_now
            return ""
        if working and asks_status(said):
            return agent.status_line()
        return ""
