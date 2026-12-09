"""Build the STT / LLM / TTS services named in config (D-004: a swap is a config change).

Imports live inside each branch so an unused provider's SDK is never loaded.
"""

import os
import re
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


def fallback_params(params: dict, c: dict) -> dict:
    """A Groq request rewritten for another OpenAI-compatible provider's config `c`."""
    out = {k: v for k, v in params.items() if k != "extra_body"}  # Groq-only reasoning_format
    return {**out, "model": c["model"], **openai_extra(c)}


async def _retry_bad_tool_call(first, again):
    """Groq checks tool calls server-side and fails the stream (APIError, mid-stream) when the
    model leaves out a required argument or garbles the tool's name: seen 1 in 7 probes. If
    nothing was streamed yet, sample once more instead of going silent."""
    started = False
    try:
        async for chunk in first:
            d = chunk.choices[0].delta if chunk.choices else None
            started = started or bool(d and (d.content or d.tool_calls))
            yield chunk
    except Exception as e:  # openai.APIError (openai is imported lazily in this module)
        bad_call = "tool call validation" in str(e) or "Failed to call a function" in str(e)
        if started or type(e).__name__ != "APIError" or not bad_call:
            raise
        logger.warning(f"🔁 Groq rejected a malformed tool call, sampling again: {str(e)[:120]}")
        async for chunk in await again():
            yield chunk
    finally:
        await first.close()


def _groq_with_fallback(fallback: str, fb_cfg: dict):
    """GroqLLMService that answers a rate-limited turn from `fallback` instead of waiting.

    Groq's free tier answers 429 + retry-after when the minute's token budget is spent, and
    the OpenAI SDK silently waits and retries (2x by default): we measured 5.3-7.4 s "LLM"
    turns. Here: no SDK retries; on 429 this turn goes to Cerebras (same qwen weights,
    ~590 ms first text), and Groq is skipped until its retry-after has passed.
    """
    import openai
    from pipecat.services.groq.llm import GroqLLMService

    base_url = {"cerebras": "https://api.cerebras.ai/v1"}[fallback]

    class GroqWithFallback(GroqLLMService):
        def __init__(self, **kwargs):
            super().__init__(**kwargs)
            self._fb_client = openai.AsyncOpenAI(
                api_key=os.environ[f"{fallback.upper()}_API_KEY"], base_url=base_url
            )
            self._groq_back_at = 0.0  # monotonic time Groq's budget refills
            self.fallbacks = 0

        async def get_chat_completions(self, context):
            adapter = self.get_llm_adapter()
            self._log_llm_response(context)
            from_ctx = await adapter.get_llm_invocation_params(
                context,
                system_instruction=self._settings.system_instruction,
                convert_developer_to_user=not self.supports_developer_role,
            )
            params = self.build_chat_completion_params(from_ctx)
            if time.monotonic() >= self._groq_back_at:
                try:  # max_retries=0: a 429 comes back in ~100 ms instead of after a hidden wait
                    client = self._client.with_options(max_retries=0)
                    first = await client.chat.completions.create(**params)
                    return _retry_bad_tool_call(
                        first, lambda: client.chat.completions.create(**params)
                    )
                except openai.RateLimitError as e:
                    wait = float(e.response.headers.get("retry-after") or 10)
                    self._groq_back_at = time.monotonic() + wait
                    # which budget ran out: TPM (all tokens), OTPM (output), RPM, TPD (daily)
                    kind = re.search(r"\(([A-Z]{3,4})\)", str(e))
                    logger.warning(
                        f"🔁 Groq 429 {kind.group(1) if kind else '?'} "
                        f"(retry-after {wait:.0f} s) → {fallback}"
                    )
            self.fallbacks += 1
            return await self._fb_client.chat.completions.create(**fallback_params(params, fb_cfg))

    return GroqWithFallback


def make_llm(cfg: dict, system_prompt: str):
    name = cfg["provider"]
    c = cfg[name]
    if name in ("groq", "cerebras"):  # both OpenAI-compatible; `extra` goes into the request
        fallback = cfg.get("rate_limit_fallback", "")
        if name == "groq" and fallback:
            Service = _groq_with_fallback(fallback, cfg[fallback])
        elif name == "groq":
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
    fb = getattr(llm, "_fb_client", None)
    if fb is not None:  # open the fallback's TLS connection too: a 429 turn shouldn't pay it
        fc = cfg[cfg["rate_limit_fallback"]]
        t0 = time.perf_counter()
        try:
            await fb.chat.completions.create(
                model=fc["model"],
                messages=[{"role": "user", "content": "hi"}],
                **{**openai_extra(fc), "max_completion_tokens": 1},
            )
            logger.info(f"🔥 fallback warm-up done in {(time.perf_counter() - t0) * 1000:.0f} ms")
        except Exception as e:
            logger.warning(f"fallback warm-up failed: {e}")
