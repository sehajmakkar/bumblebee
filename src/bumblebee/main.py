"""Bumblebee v0: mic → Deepgram STT → Gemini → Cartesia TTS → speaker, in Hinglish.

Run: uv run bumblebee   (wired headphones on; Ctrl+C to quit)
"""

import asyncio
import json
import os
import threading
import time
from pathlib import Path

from loguru import logger
from pipecat.audio.turn.smart_turn.base_smart_turn import SmartTurnParams
from pipecat.audio.turn.smart_turn.local_smart_turn_v3 import LocalSmartTurnAnalyzerV3
from pipecat.audio.vad.silero import SileroVADAnalyzer
from pipecat.audio.vad.vad_analyzer import VADParams
from pipecat.frames.frames import TTSSpeakFrame
from pipecat.observers.user_bot_latency_observer import MeasuredFrom, UserBotLatencyObserver
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.runner import PipelineRunner
from pipecat.pipeline.worker import PipelineParams, PipelineWorker
from pipecat.processors.aggregators.llm_context import LLMContext
from pipecat.processors.aggregators.llm_response_universal import (
    LLMContextAggregatorPair,
    LLMUserAggregatorParams,
)
from pipecat.transports.base_transport import TransportParams
from pipecat.transports.local.audio import LocalAudioTransport, LocalAudioTransportParams
from pipecat.turns.user_start.vad_user_turn_start_strategy import VADUserTurnStartStrategy
from pipecat.turns.user_turn_strategies import UserTurnStrategies

from bumblebee.agent.executor import ConfirmGate, Executor, is_clear_answer
from bumblebee.agent.search import Search
from bumblebee.agent.tools import default_tools, finder_selection
from bumblebee.agent.worker import AgentWorker
from bumblebee.config import ROOT, load_config
from bumblebee.context.injector import ContextPrefetcher, ScreenContext
from bumblebee.context.pointing import PointerTracker
from bumblebee.context.snapshot import (
    capture_front,
    screen_capture_allowed,
    take_snapshot,
    trusted,
)
from bumblebee.context.vision import Vision
from bumblebee.hotkey import setup_hotkey
from bumblebee.pipeline.backchannel import BackchannelUserTurnStartStrategy
from bumblebee.pipeline.bargein_meter import BargeInMeter
from bumblebee.pipeline.cutoff_meter import CutoffMeter
from bumblebee.pipeline.echo_guard import (
    BotSpeech,
    BotSpeechTracker,
    EchoGuardUserTurnStartStrategy,
)
from bumblebee.pipeline.hinglish_turn import HinglishTurnStopStrategy
from bumblebee.pipeline.input_recorder import InputRecorder
from bumblebee.pipeline.mic_gate import MicGate
from bumblebee.pipeline.reply_guard import EmptyReplyGuard
from bumblebee.pipeline.reply_history import (
    ReplyRecorder,
    UserTurnMerger,
    drop_unfinished,
    fix_context,
)
from bumblebee.pipeline.script_filter import ScriptFilter
from bumblebee.pipeline.think_filter import ThinkFilter
from bumblebee.pipeline.thought_filter import ThoughtFilter
from bumblebee.pipeline.turn_capture import TurnCapture
from bumblebee.providers import make_llm, make_stt, make_tts, warm_up_llm

PERSONA = (Path(__file__).parent / "prompts" / "persona.md").read_text()
TURNS_LOG = ROOT / "logs" / "turns.jsonl"
RUN_ID = time.strftime("%Y-%m-%dT%H:%M:%S")  # groups turns.jsonl rows by process run


def describe(cfg: dict) -> str:
    """One-line provider summary, logged with every turn so analyses know what ran."""
    stt, llm, tts_cfg = (cfg[k][cfg[k]["provider"]] for k in ("stt", "llm", "tts"))
    voice = tts_cfg.get("voice") or tts_cfg.get("voice_name") or tts_cfg["voice_id"]
    tts = f"{tts_cfg.get('model', 'sonic-3.6')}/{voice}"
    return (
        f"STT {cfg['stt']['provider']} {stt['model']} · LLM {cfg['llm']['provider']} {llm['model']}"
        f" · TTS {cfg['tts']['provider']} {tts} · {cfg['audio']['transport']}"
    )


def build_task(cfg: dict) -> PipelineWorker:
    a, v = cfg["audio"], cfg["vad"]

    # Transport: mic + speaker, opened once and kept open (Day 1: startup costs ~11 ms).
    # "vpio" = Apple voice processing (echo cancellation, D-012); "pyaudio" = raw, no AEC.
    io = dict(
        audio_in_enabled=True,
        audio_out_enabled=True,
        audio_in_sample_rate=a["in_sample_rate"],
        audio_out_sample_rate=a["out_sample_rate"],
    )
    transport = None
    guard_on = cfg["echo_guard"]["enabled"]
    if a["transport"] == "vpio":
        from bumblebee.transports.vpio import VPIOTransport

        try:
            transport = VPIOTransport(TransportParams(**io), agc=a["vpio_agc"])
        except Exception as err:  # e.g. an audio device VPIO can't drive
            logger.error(f"VPIO unavailable ({err}); falling back to PyAudio + echo guard")
            guard_on = True  # no AEC → the text-level guard must protect barge-in
    if transport is None:
        transport = LocalAudioTransport(LocalAudioTransportParams(**io))

    # The three providers (picked in config): each keeps one connection open per session.
    stt = make_stt(cfg["stt"])
    llm = make_llm(cfg["llm"], PERSONA)
    tts = make_tts(cfg["tts"])
    providers = describe(cfg)
    logger.info(f"providers: {providers}")

    # Conversation memory + turn-taking. The user aggregator collects transcripts into a turn.
    # Silero VAD says "speech started/stopped". Smart Turn v3 (Pipecat's default stop strategy)
    # then decides whether the turn is actually over.
    # Turn START: with AEC, Pipecat's default (VAD → instant barge-in). Without AEC (or as a
    # backstop), our echo guard: while the bot talks, only real new words can interrupt (C-003).
    speech = BotSpeech()
    e = cfg["echo_guard"]
    t = cfg["turn"]
    start = None
    if t.get("backchannel_pause", False) and hasattr(transport.output(), "pause"):
        # D-026: VAD speech while the bot talks pauses the speaker (silent at once, as before)
        # and the transcript decides: backchannel → resume, real words → interrupt.
        start = [
            BackchannelUserTurnStartStrategy(
                player=transport.output(),
                max_speech_secs=t.get("backchannel_max_speech_secs", 0.8),
                words_wait_secs=t.get("backchannel_words_wait_secs", 1.0),
            )
        ]
    elif t.get("backchannel_filter", False):
        # VAD start stays instant (5 ms barge-in); the transcript-based start (Pipecat's
        # TranscriptionUserTurnStartStrategy) is swapped for one that ignores "हाँ"/"अच्छा"/"जी"
        # while the bot speaks (backchannel.py).
        start = [VADUserTurnStartStrategy(), BackchannelUserTurnStartStrategy()]
    if guard_on:
        start = [
            EchoGuardUserTurnStartStrategy(
                speech,
                min_novel_words=e["min_novel_words"],
                strong_novel_words=e["strong_novel_words"],
                max_echo_overlap=e["max_echo_overlap"],
                tail_secs=e["tail_secs"],
            )
        ]
    # Turn STOP: Smart Turn v3 (audio model) + Hinglish transcript check (hinglish_turn.py)
    # Day 7: the executor (concept 15, D-033): tools the LLM may call, gated by risk class
    ag = cfg.get("agent", {})
    executor = agent = None
    if ag.get("enabled", False):
        executor = Executor(
            default_tools(),
            ROOT / "logs" / "actions.jsonl",
            RUN_ID,
            dry_run=ag.get("dry_run", True),
            confirm_secs=ag.get("confirm_secs", 20.0),
            max_steps=ag.get("max_steps", 6),
            selected=finder_selection,
        )
        search = Search(cfg.get("search", {}))
        if os.environ.get("TAVILY_API_KEY"):  # D-040: live facts and weather
            executor.tools |= {t.name: t for t in search.tools()}
        if ag.get("worker", {}).get("enabled", False):  # M1: do_task → background agent
            agent = AgentWorker(
                executor, ag["worker"], ROOT / "logs" / "agent.jsonl", RUN_ID, search=search
            )
            executor.agent = agent
            executor.tools["do_task"] = agent.tool()
        executor.register(llm)
    context = LLMContext()  # tools are attached per turn by ConfirmGate (command words only)

    def bot_asked() -> bool:  # did the bot's last reply ask the user something?
        for m in reversed(context.get_messages()):
            if isinstance(m, dict) and m.get("role") == "assistant":
                return str(m.get("content", "")).rstrip().endswith("?")
        return False

    stop = HinglishTurnStopStrategy(
        turn_analyzer=LocalSmartTurnAnalyzerV3(
            params=SmartTurnParams(stop_secs=t["smart_turn_fallback_secs"])
        ),
        grace_secs=t["transcript_grace_secs"],
        statement_grace_secs=t.get("statement_grace_secs", t["transcript_grace_secs"]),
        filler_hold_secs=t.get("filler_hold_secs", 0.0),
        answer_hold_secs=t.get("answer_hold_secs", 0.0),
        bot_asked=bot_asked,
        answer_now=(lambda text: executor.pending is not None and is_clear_answer(text))
        if executor
        else None,
    )
    aggregators = LLMContextAggregatorPair(
        context,
        user_params=LLMUserAggregatorParams(
            vad_analyzer=SileroVADAnalyzer(
                params=VADParams(
                    confidence=v["confidence"], start_secs=v["start_secs"], stop_secs=v["stop_secs"]
                )
            ),
            user_turn_strategies=UserTurnStrategies(start=start, stop=[stop]),
        ),
    )

    # Mic gate = the hotkey's mute switch: muted → no audio reaches VAD/STT at all.
    h = cfg["hotkey"]
    gate = MicGate(muted=h["enabled"] and h["start_muted"])

    debug = []
    if os.getenv("BUMBLEBEE_DUMP_AUDIO"):  # hear exactly what STT/VAD hear (C-006)
        debug = [InputRecorder(ROOT / "logs" / f"input_{a['transport']}.wav")]

    # C-015: on a barge-in, save what the LLM wrote (whole sentences), not the heard fragment
    fix_history = cfg["llm"].get("save_generated_on_interrupt", True)
    recorder = ReplyRecorder()

    @aggregators.assistant().event_handler("on_assistant_turn_stopped")
    async def on_assistant_turn_stopped(_aggregator, message):
        generated = recorder.take()
        if fix_history and message.interrupted:
            fix_context(context, message.content, generated)
        elif not message.interrupted and message.content:
            drop_unfinished(context, message.content)  # "Arrow" spiral, Dec 6 03:19

    # Endpointing's silent failure: you start again right after the turn closed (cut-off)
    cutoffs = CutoffMeter(ROOT / "logs" / "cutoffs.jsonl", RUN_ID)

    @aggregators.user().event_handler("on_user_turn_stopped")
    async def on_user_turn_stopped(_aggregator, _strategy, message):
        cutoffs.turn_stopped(message.content)

    # Day 6: read the screen while you speak (a thread, ~tens of ms), use it when the LLM starts
    screen = []
    prefetcher = None
    vision = None
    if cfg.get("context", {}).get("enabled", False):
        c = cfg["context"]
        if not trusted(prompt=True):  # opens the macOS prompt once
            logger.warning(
                "🖥️ No Accessibility permission: only the app name is known. Turn it on for this "
                "terminal app in System Settings → Privacy & Security → Accessibility."
            )
        if c.get("vision", False):
            if not screen_capture_allowed(prompt=True):  # opens the macOS prompt once
                logger.warning(
                    "👁️ No Screen Recording permission: vision turns will say they can't look. "
                    "Turn it on for this terminal app (System Settings → Privacy & Security → "
                    "Screen Recording), then restart that app."
                )
            vision = Vision(c.get("vision_groq_model", ""), c.get("vision_google_model", ""))
        max_px = c.get("vision_max_px", 1024)
        prefetcher = ContextPrefetcher(
            lambda: take_snapshot(c.get("max_chars", 1500)),
            capture=(lambda: capture_front(max_px)) if vision else None,
        )
        # The first system-wide AX query in a process fails (kAXErrorCannotComplete);
        # spend it at startup so the first live turn reads warm (~15 ms, not ~90 ms).
        threading.Thread(target=take_snapshot, daemon=True, name="ax-warmup").start()
        tracker = None
        if c.get("pointing", False):  # concept 20: the mouse, 30 Hz, last 10 s
            tracker = PointerTracker()
            tracker.start()
        screen = [
            ScreenContext(
                prefetcher,
                ROOT / "logs" / "context.jsonl",
                RUN_ID,
                c.get("wait_secs", 0.15),
                vision=vision,
                vision_timeout_secs=c.get("vision_timeout_secs", 3.0),
                filler=c.get("vision_filler", "") if vision else "",
                filler_after_secs=c.get("vision_filler_after_secs", 1.0),
                keep_secs=c.get("vision_keep_secs", 180.0),
                kept_timeout_secs=c.get("vision_kept_timeout_secs", 3.0),
                tracker=tracker,
                on_files=executor.set_files if executor else None,
            )
        ]

    @aggregators.user().event_handler("on_user_turn_started")
    async def on_user_turn_started(_aggregator, _strategy):
        if prefetcher:
            prefetcher.start()
        await cutoffs.turn_started()

    capture = []
    if os.getenv("BUMBLEBEE_CAPTURE"):  # clips of what you say → bench/stt (gitignored)
        session = "session-" + RUN_ID.replace(":", "")
        capture = [TurnCapture(ROOT / "bench" / "stt" / "audio" / session)]

    pipeline = Pipeline(
        [
            transport.input(),  # mic audio frames
            gate,  # ⌃⌥Space mute/unmute (hotkey.py)
            *debug,
            stt,  # audio → transcription frames (partials + finals)
            aggregators.user(),  # VAD + turn detection → "user turn done" → context to LLM
            *capture,  # BUMBLEBEE_CAPTURE=1: save what you say for the STT benchmark
            UserTurnMerger(cfg["llm"].get("history_max_messages", 0)),  # merge + cap history
            *screen,  # Day 6: <screen> block on this turn's message (prefetched at speech start)
            *([ConfirmGate(executor)] if executor else []),  # a parked action: your words decide
            llm,  # context → streamed text tokens
            ThinkFilter(),  # never speak <think>…</think> (C-009)
            # …nor planning without the tags: "I should use do_task" (C-041)
            ThoughtFilter(context, tuple(executor.tools) if executor else ()),
            ScriptFilter(),  # only Devanagari + Latin reach the TTS (Bengali/Korean/Cyrillic leaks)
            EmptyReplyGuard(cfg["llm"]["empty_reply_fallback"]),  # every turn speaks (C-011)
            recorder,  # the reply as generated, for the history fix (C-015)
            BotSpeechTracker(speech),  # remember what the bot is about to say (for the echo guard)
            tts,  # text (chunked into sentences) → streamed audio frames
            transport.output(),  # audio → speaker (and gets flushed on interruption)
            aggregators.assistant(),  # what the bot actually said → back into context
        ]
    )

    latency = UserBotLatencyObserver()
    bargein = BargeInMeter(ROOT / "logs" / "bargein.jsonl", RUN_ID, cfg["vad"]["start_secs"])
    if hasattr(transport.output(), "on_flush"):  # VPIO only; PyAudio has no flush hook
        transport.output().on_flush = bargein.flushed
        transport.output().on_resume = bargein.resumed

    @latency.event_handler("on_latency_breakdown")
    async def on_breakdown(_observer, breakdown):
        if breakdown.measured_from != MeasuredFrom.USER_SILENCE:
            return  # greeting / turns without a measured end of speech aren't V2V samples
        print("\n" + "\n".join(breakdown.turn_contribution_lines()))
        TURNS_LOG.parent.mkdir(exist_ok=True)
        with TURNS_LOG.open("a") as f:
            row = {
                "ts": time.time(),
                "run": RUN_ID,
                "providers": providers,
                **breakdown.model_dump(mode="json"),
            }
            f.write(json.dumps(row) + "\n")

    worker = PipelineWorker(
        pipeline,
        params=PipelineParams(
            audio_in_sample_rate=a["in_sample_rate"],
            audio_out_sample_rate=a["out_sample_rate"],
            enable_metrics=True,  # services report TTFB → feeds the latency breakdown
        ),
        observers=[latency, bargein, cutoffs],
        enable_rtvi=False,  # RTVI is a client/UI protocol; we have no client yet
        idle_timeout_secs=None,  # don't auto-quit when you go quiet
    )
    worker.gate = gate
    if agent is not None:  # the agent speaks when its task ends, outside any user turn
        agent.speak = lambda text: worker.queue_frames([TTSSpeakFrame(text)])

    async def warm_up():  # run at startup, overlapping pipeline start-up
        await asyncio.gather(
            warm_up_llm(llm, cfg["llm"], PERSONA), *([vision.warm_up()] if vision else [])
        )

    worker.warm_up = warm_up
    return worker


async def amain() -> None:
    cfg = load_config()
    task = build_task(cfg)
    logger.info("Bumblebee ready. Bolo! (Ctrl+C to quit)")
    warm = asyncio.create_task(task.warm_up())  # overlaps with pipeline start-up
    hotkey = await setup_hotkey(task.gate, cfg["hotkey"])
    runner = PipelineRunner(handle_sigint=True)
    await runner.add_workers(task)
    await runner.run()
    warm.cancel()
    if hotkey:
        hotkey.stop()


def run() -> None:
    asyncio.run(amain())


if __name__ == "__main__":
    run()
