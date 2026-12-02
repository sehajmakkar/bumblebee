"""Load config/default.toml (plus secrets from .env)."""

import tomllib
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]


def load_config(path: Path = ROOT / "config" / "default.toml") -> dict[str, Any]:
    load_dotenv(ROOT / ".env")
    return tomllib.loads(path.read_text())
