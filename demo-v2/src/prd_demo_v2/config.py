"""Machine-local configuration for the V2 demo.

Lives at ``~/.config/prd-demo-v2/config.yaml`` (override the directory with
``PRD_DEMO_V2_CONFIG_DIR``), never inside the pack. No secrets are stored here:
the default model is local Ollama (optional) with a deterministic offline fallback.
Daily push / email is intentionally not configured in V2.
"""
from __future__ import annotations

import os
import threading
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, field_validator

LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}

# Repository-relative assets (editable install: src/prd_demo_v2 -> demo-v2/)
DEMO_ROOT = Path(__file__).resolve().parents[2]
PROMPTS_DIR = DEMO_ROOT / "prompts"
SEED_PACK_DIR = DEMO_ROOT / "fixtures" / "seed-pack"
WEB_DIST_DIR = Path(os.environ.get("PRD_DEMO_V2_WEB_DIST", DEMO_ROOT / "web" / "dist"))

HOST = "127.0.0.1"  # hard-coded loopback bind; there is no remote surface
DEFAULT_PORT = 8788


def config_dir() -> Path:
    return Path(os.environ.get("PRD_DEMO_V2_CONFIG_DIR", Path.home() / ".config" / "prd-demo-v2"))


def cache_dir() -> Path:
    return Path(os.environ.get("PRD_DEMO_V2_CACHE_DIR", Path.home() / ".cache" / "prd-demo-v2"))


class Settings(BaseModel):
    pack_path: str | None = None
    # auto    = use Ollama if reachable, else the deterministic offline extractive summarizer
    # ollama  = Ollama only; an outage is shown as a diagnostic with Retry (no fallback)
    # offline = never call a model; deterministic extractive summarizer only
    model_provider: Literal["auto", "ollama", "offline"] = "auto"
    ollama_url: str = "http://127.0.0.1:11434"
    model_name: str = "qwen2.5:14b"
    model_timeout_s: float = 120.0
    # STUB: a user-owned OpenAI-compatible endpoint. Off; not wired up.
    remote_endpoint: str | None = None
    remote_ack_paper_text_leaves_machine: bool = False
    demo_unlock_premium: bool = True
    port: int = DEFAULT_PORT

    @field_validator("ollama_url")
    @classmethod
    def _ollama_loopback(cls, v: str) -> str:
        from urllib.parse import urlparse

        host = urlparse(v).hostname or ""
        if host not in LOOPBACK_HOSTS:
            raise ValueError(
                "ollama_url must point at localhost; remote models are not enabled in this demo"
            )
        return v.rstrip("/")


_lock = threading.Lock()


def config_path() -> Path:
    return config_dir() / "config.yaml"


def load_settings() -> Settings:
    p = config_path()
    if p.exists():
        data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
        try:
            # Ignore leftover V1-only keys if a config was copied by hand.
            known = set(Settings.model_fields)
            data = {k: v for k, v in data.items() if k in known} if isinstance(data, dict) else {}
            return Settings(**data)
        except Exception:
            return Settings(pack_path=data.get("pack_path") if isinstance(data, dict) else None)
    return Settings()


def save_settings(s: Settings) -> None:
    with _lock:
        p = config_path()
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(".tmp")
        tmp.write_text(
            "# prd-demo-v2 machine-local config (not part of the pack; no secrets)\n"
            + yaml.safe_dump(s.model_dump(), sort_keys=False),
            encoding="utf-8",
        )
        tmp.replace(p)
