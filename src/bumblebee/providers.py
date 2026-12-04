"""Build the STT / LLM / TTS services named in config (D-004: a swap is a config change).

Imports live inside each branch so an unused provider's SDK is never loaded.
"""

import os
import time

from loguru import logger
from pipecat.transcriptions.language import Language


def make_stt(cfg: dict):
    name = cfg["provider"]
    c = cfg[name]
    if name == "sarvam":
        from pipecat.services.sarvam.stt import SarvamSTTService

        return SarvamSTTService(
            api_key=os.environ["SARVAM_API_KEY"],
            mode=c["mode"],
            settings=SarvamSTTService.Settings(model=c["model"], language=Language(c["language"])),
        )
    if name == "deepgram":
        from pipecat.services.deepgram.stt import DeepgramSTTService

        return DeepgramSTTService(
            api_key=os.environ["DEEPGRAM_API_KEY"],
            settings=DeepgramSTTService.Settings(model=c["model"], language=c["language"]),
        )
    raise ValueError(f"unknown stt provider {name!r}")


# Request params the OpenAI SDK accepts as keyword arguments. Anything else (Groq's
# reasoning_format, …) must go inside extra_body, or the SDK raises TypeError before
# sending anything (C-010).
OPENAI_SDK_KWARGS = {
    "reasoning_effort",
    "temperature",
    "top_p",
    "max_tokens",
    "max_completion_tokens",
    "seed",
}


def openai_extra(c: dict) -> dict:
    """Pipecat Settings.extra for an OpenAI-compatible service, split SDK kwargs vs extra_body."""
    extra = {k: v for k, v in c.items() if k in OPENAI_SDK_KWARGS}
    body = {k: v for k, v in c.items() if k != "model" and k not in OPENAI_SDK_KWARGS}
    if body:
        extra["extra_body"] = body
    return extra


def make_llm(cfg: dict, system_prompt: str):
    name = cfg["provider"]
    c = cfg[name]
    if name in ("groq", "cerebras"):  # both OpenAI-compatible; `extra` goes into the request
        if name == "groq":
            from pipecat.services.groq.llm import GroqLLMService as Service
        else:
            from pipecat.services.cerebras.llm import CerebrasLLMService as Service
        return Service(
            api_key=os.environ[f"{name.upper()}_API_KEY"],
            settings=Service.Settings(
                model=c["model"],
                system_instruction=system_prompt,
                extra=openai_extra(c),
            ),
        )
    if name == "google":
        from pipecat.services.google.llm import GoogleLLMService

        return GoogleLLMService(
            api_key=os.environ["GOOGLE_API_KEY"],
            settings=GoogleLLMService.Settings(
                model=c["model"],
                system_instruction=system_prompt,
                max_tokens=c.get("max_tokens", 256),  # Pipecat default is 4096
            ),  # thinking: Pipecat sends the lowest level for known models (flash-lite: minimal)
        )
    raise ValueError(f"unknown llm provider {name!r}")


def make_tts(cfg: dict):
    name = cfg["provider"]
    c = cfg[name]
    if name == "sarvam":
        from pipecat.services.sarvam.tts import SarvamTTSService

        return SarvamTTSService(
            api_key=os.environ["SARVAM_API_KEY"],
            settings=SarvamTTSService.Settings(
                model=c["model"], voice=c["voice"], language=Language(c["language"])
            ),
        )
    if name == "cartesia":
        from pipecat.services.cartesia.tts import CartesiaTTSService

        return CartesiaTTSService(
            api_key=os.environ["CARTESIA_API_KEY"],
            settings=CartesiaTTSService.Settings(
                voice=c["voice_id"], language=Language(c["language"])
            ),
        )
    raise ValueError(f"unknown tts provider {name!r}")


async def warm_up_llm(llm, cfg: dict, system_prompt: str) -> None:
    """One tiny request at startup through the service's own client (Day 3 latency trim).

    Opens the TLS connection the first real turn will reuse (Pipecat's pool never expires
    idle connections) and lets the provider cache the system-prompt prefix.
    Measured offline: first-call TTFT median 253 → 155 ms.
    """
    name = cfg["provider"]
    if name not in ("groq", "cerebras"):
        return
    c = cfg[name]
    t0 = time.perf_counter()
    try:
        await llm._client.chat.completions.create(
            model=c["model"],
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": "hi"},
            ],
            **{**openai_extra(c), "max_completion_tokens": 1},
        )
        logger.info(f"🔥 LLM warm-up done in {(time.perf_counter() - t0) * 1000:.0f} ms")
    except Exception as e:  # never let a warm-up failure stop the bot
        logger.warning(f"LLM warm-up failed: {e}")
