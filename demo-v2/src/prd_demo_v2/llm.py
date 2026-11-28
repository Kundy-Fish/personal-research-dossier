"""Local model access (Ollama on localhost only) and prompt loading.

There is no vendor API key anywhere. If Ollama is not reachable, callers either
fall back to the deterministic offline path (provider ``auto``/``offline``) or
surface a single diagnostic with Retry (provider ``ollama``).
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import httpx

from .config import PROMPTS_DIR, Settings


class ModelUnavailable(Exception):
    pass


class ModelBadOutput(Exception):
    pass


def load_prompt(name: str) -> tuple[str, str]:
    """Return (prompt_id, template). prompt_id = file stem, e.g. 'summary.v1'."""
    p = Path(PROMPTS_DIR) / f"{name}.md"
    return p.stem, p.read_text(encoding="utf-8")


def render(template: str, **kw) -> str:
    out = template
    for k, v in kw.items():
        out = out.replace("{{" + k + "}}", str(v))
    return out


def ollama_health(s: Settings, timeout: float = 1.5) -> dict:
    if s.model_provider == "offline":
        return {"provider": "offline", "reachable": False, "model_present": False,
                "message": "Offline mode: deterministic extractive summaries, no model calls."}
    try:
        r = httpx.get(f"{s.ollama_url}/api/tags", timeout=timeout)
        r.raise_for_status()
        names = [m.get("name", "") for m in r.json().get("models", [])]
        present = s.model_name in names or (
            ":" not in s.model_name and any(n.split(":")[0] == s.model_name for n in names))
        msg = (f"Ollama is up; model {s.model_name} is available." if present else
               f"Ollama is up but model {s.model_name} is not pulled (run: ollama pull {s.model_name}).")
        return {"provider": s.model_provider, "reachable": True, "model_present": present, "message": msg}
    except Exception as e:
        fb = " Using the offline extractive fallback." if s.model_provider == "auto" else ""
        return {"provider": s.model_provider, "reachable": False, "model_present": False,
                "message": f"Ollama not reachable at {s.ollama_url} ({type(e).__name__}).{fb}"}


def model_ready(s: Settings) -> bool:
    h = ollama_health(s)
    return h["reachable"] and h["model_present"]


def generate_json(s: Settings, prompt: str, seed: int = 7) -> dict:
    try:
        r = httpx.post(
            f"{s.ollama_url}/api/generate",
            json={"model": s.model_name, "prompt": prompt, "format": "json", "stream": False,
                  "options": {"temperature": 0, "seed": seed}},
            timeout=s.model_timeout_s,
        )
        r.raise_for_status()
    except Exception as e:
        raise ModelUnavailable(f"Ollama call failed at {s.ollama_url} ({type(e).__name__}: {e})")
    text = r.json().get("response", "")
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", text, re.S)
        if m:
            try:
                return json.loads(m.group(0))
            except json.JSONDecodeError:
                pass
    raise ModelBadOutput("Model did not return valid JSON.")
