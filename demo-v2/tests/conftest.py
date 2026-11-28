import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def _isolated_dirs(tmp_path, monkeypatch):
    monkeypatch.setenv("PRD_DEMO_V2_CONFIG_DIR", str(tmp_path / "config"))
    monkeypatch.setenv("PRD_DEMO_V2_CACHE_DIR", str(tmp_path / "cache"))


@pytest.fixture(scope="session")
def pdfs(tmp_path_factory) -> Path:
    from prd_demo_v2.fixtures import make_fixtures
    out = tmp_path_factory.mktemp("pdfs")
    make_fixtures(out)
    return out


@pytest.fixture
def seed_pack(tmp_path) -> Path:
    from prd_demo_v2.pack import init_pack
    return init_pack(tmp_path / "pack", seed=True)


class _FakeOllama(BaseHTTPRequestHandler):
    """Minimal stand-in for Ollama's /api/tags and /api/generate (no network, no model)."""
    responses: dict = {}

    def log_message(self, *a):
        pass

    def _send(self, obj):
        body = json.dumps(obj).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self._send({"models": [{"name": "fake:1b"}]})

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        prompt = json.loads(self.rfile.read(n))["prompt"]
        if "three-point summary" in prompt:
            out = self.responses["summary"]
        elif "ONLY papers in their personal library" in prompt:
            out = self.responses["layer2"]
        elif "drill-down panels" in prompt:
            out = self.responses["layer1"]
        else:
            out = self.responses["layer3"]
        self._send({"response": json.dumps(out)})


@pytest.fixture
def fake_ollama():
    srv = HTTPServer(("127.0.0.1", 0), _FakeOllama)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    yield srv, _FakeOllama
    srv.shutdown()
