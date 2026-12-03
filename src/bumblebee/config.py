"""Load config/default.toml (plus secrets from .env)."""

import os
import tomllib
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]


def load_config(path: Path = ROOT / "config" / "default.toml") -> dict[str, Any]:
    """BUMBLEBEE_LLM=cerebras overrides [llm].provider for one run (test sessions, D-017)."""
    load_dotenv(ROOT / ".env")
    cfg = tomllib.loads(path.read_text())
    if llm := os.environ.get("BUMBLEBEE_LLM"):
        cfg["llm"]["provider"] = llm
    return cfg
