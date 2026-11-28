"""Headless Chrome walk-through for demo V2 (no Playwright required).

Starts nothing: point it at a running `prd-demo-v2 serve` with a seed pack already open.
Checks the literature list, 3D canvas, roadmap, provenance graph, golden quotes,
identity line, and the push-deferred note. Saves a screenshot.

  python scripts/e2e_browser.py --url http://127.0.0.1:8788 --shots /tmp/prd-v2-shots
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

CHROME = os.environ.get("CHROME") or shutil.which("google-chrome") or shutil.which("google-chrome-stable") or shutil.which("chromium")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:8788")
    ap.add_argument("--shots", default="/tmp/prd-v2-shots")
    a = ap.parse_args()
    if not CHROME:
        print("no Chrome/Chromium binary found; skip browser e2e")
        return 0
    shots = Path(a.shots)
    shots.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="prd-v2-chrome-") as td:
        profile = str(Path(td) / "profile")
        png = shots / "studio.png"
        html = shots / "dom.html"
        common = [
            CHROME, "--headless=new", "--disable-gpu", "--no-sandbox", "--disable-dev-shm-usage",
            f"--user-data-dir={profile}", "--window-size=1440,900",
            "--virtual-time-budget=12000",
        ]
        subprocess.run(common + [f"--screenshot={png}", a.url], check=True, capture_output=True, timeout=60)
        dump = subprocess.run(common + ["--dump-dom", a.url], check=True, capture_output=True, timeout=60, text=True)
        html.write_text(dump.stdout)
    text = html.read_text()
    checks = {
        "root": 'id="root"' in text or "data-testid" in text,
        "literature list": 'data-testid="literature-list"' in text,
        "citation graph": 'data-testid="citation-graph"' in text,
        "canvas": "<canvas" in text,
        "roadmap": 'data-testid="summary-roadmap"' in text or "Methodology" in text,
        "quotes": 'data-testid="golden-quotes"' in text or "Golden quotes" in text,
        "push note": "deferred" in text.lower() and "mobile" in text.lower(),
        "identity": 'data-testid="identity-line"' in text or "You are an expert" in text,
        "provenance": 'data-testid="provenance-graph"' in text or "Provenance" in text,
    }
    missing = [k for k, ok in checks.items() if not ok]
    print(f"screenshot: {png} ({png.stat().st_size} bytes)")
    print("DOM checks:", ", ".join(f"{k}={'ok' if v else 'MISSING'}" for k, v in checks.items()))
    if missing:
        raise SystemExit("browser e2e missing: " + ", ".join(missing))
    if png.stat().st_size < 20_000:
        raise SystemExit("screenshot is suspiciously small; the 3D canvas may not have painted")
    print("E2E OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
