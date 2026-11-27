"""Machine-local configuration.

Lives at ``~/.config/prd-demo/config.yaml`` (override the directory with
``PRD_DEMO_CONFIG_DIR``), never inside the pack. No secrets are stored here:
the default model is local Ollama and the default mail path is a written
``.eml`` plus an optional credential-less localhost catcher (Mailpit).
"""
from __future__ import annotations

import os
import threading
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field, field_validator

LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}

# Repository-relative assets (editable install: src/prd_demo -> demo/)
DEMO_ROOT = Path(__file__).resolve().parents[2]
PROMPTS_DIR = DEMO_ROOT / "prompts"
SEED_PACK_DIR = DEMO_ROOT / "fixtures" / "seed-pack"
WEB_DIST_DIR = Path(os.environ.get("PRD_DEMO_WEB_DIST", DEMO_ROOT / "web" / "dist"))

HOST = "127.0.0.1"  # hard-coded loopback bind; there is no remote surface
DEFAULT_PORT = 8787


def config_dir() -> Path:
    return Path(os.environ.get("PRD_DEMO_CONFIG_DIR", Path.home() / ".config" / "prd-demo"))


def cache_dir() -> Path:
    return Path(os.environ.get("PRD_DEMO_CACHE_DIR", Path.home() / ".cache" / "prd-demo"))


class Settings(BaseModel):
    pack_path: str | None = None
    # auto    = use Ollama if reachable, else the deterministic offline extractive summarizer
    # ollama  = Ollama only; an outage is shown as a diagnostic with Retry (no fallback)
    # offline = never call a model; deterministic extractive summarizer only
    model_provider: Literal["auto", "ollama", "offline"] = "auto"
    ollama_url: str = "http://127.0.0.1:11434"
    model_name: str = "qwen2.5:14b"
    model_timeout_s: float = 120.0
    # STUB (round 1): a user-owned OpenAI-compatible endpoint. Off; not wired up.
    remote_endpoint: str | None = None
    remote_ack_paper_text_leaves_machine: bool = False
    smtp_enabled: bool = True
    smtp_host: str = "127.0.0.1"
    smtp_port: int = 1025
    digest_to: str = "me@localhost.test"
    digest_from: str = "prd-demo@localhost.test"
    digest_time: str = "08:00"
    schedule_enabled: bool = True
    demo_unlock_premium: bool = True
    port: int = DEFAULT_PORT

    @field_validator("ollama_url")
    @classmethod
    def _ollama_loopback(cls, v: str) -> str:
        from urllib.parse import urlparse

        host = urlparse(v).hostname or ""
        if host not in LOOPBACK_HOSTS:
            raise ValueError(
                "ollama_url must point at localhost; remote models need the (round-2) opt-in path"
            )
        return v.rstrip("/")

    @field_validator("smtp_host")
    @classmethod
    def _smtp_loopback(cls, v: str) -> str:
        if v not in LOOPBACK_HOSTS:
            raise ValueError("smtp_host must be a localhost catcher (e.g. Mailpit at 127.0.0.1:1025)")
        return v

    @field_validator("digest_time")
    @classmethod
    def _hhmm(cls, v: str) -> str:
        h, _, m = v.partition(":")
        if not (h.isdigit() and m.isdigit() and 0 <= int(h) < 24 and 0 <= int(m) < 60):
            raise ValueError("digest_time must be HH:MM")
        return f"{int(h):02d}:{int(m):02d}"


_lock = threading.Lock()


def config_path() -> Path:
    return config_dir() / "config.yaml"


def load_settings() -> Settings:
    p = config_path()
    if p.exists():
        data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
        try:
            return Settings(**data)
        except Exception:
            # A hand-broken config must not brick the demo; fall back to defaults.
            return Settings(pack_path=data.get("pack_path") if isinstance(data, dict) else None)
    return Settings()


def save_settings(s: Settings) -> None:
    with _lock:
        p = config_path()
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(".tmp")
        tmp.write_text(
            "# prd-demo machine-local config (not part of the pack; no secrets)\n"
            + yaml.safe_dump(s.model_dump(), sort_keys=False),
            encoding="utf-8",
        )
        tmp.replace(p)
