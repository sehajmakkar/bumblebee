"""Build the STT / LLM / TTS services named in config (D-004: a swap is a config change).

Imports live inside each branch so an unused provider's SDK is never loaded.
"""

import os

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
                extra={k: v for k, v in c.items() if k != "model"},  # reasoning_effort, …
            ),
        )
    if name == "google":
        from pipecat.services.google.llm import GoogleLLMService

        return GoogleLLMService(
            api_key=os.environ["GOOGLE_API_KEY"],
            settings=GoogleLLMService.Settings(model=c["model"], system_instruction=system_prompt),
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
