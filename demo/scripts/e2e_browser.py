"""Optional browser E2E walk-through of the demo flow (headless Chrome via Playwright).

Not needed to run the demo. One-line setup: pip install -e ".[e2e]" (Playwright), plus a
Chrome/Chromium binary (set CHROME=/path/to/chrome, or run `playwright install chromium`).
Covers pointer-drag right/left, arrow-key swipe, the "Not filed yet" list, layers and digest.

  python scripts/e2e_browser.py --url http://127.0.0.1:8787 --pack /tmp/prd-e2e-pack --shots /tmp/shots

Expects a running agent (`prd-demo serve`). It seeds a NEW pack at --pack (folder must not exist or be empty).
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from prd_demo.fixtures import two_column_pdf_bytes

HERE = Path(__file__).resolve().parents[1]
PDFS = HERE / "fixtures" / "pdfs"


def drag(page, dx: int):
    box = page.locator("article.card header").bounding_box()
    x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    page.mouse.move(x, y)
    page.mouse.down()
    for i in range(1, 11):
        page.mouse.move(x + dx * i / 10, y)
    page.mouse.up()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:8787")
    ap.add_argument("--pack", default="/tmp/prd-e2e-pack")
    ap.add_argument("--shots", default="/tmp/prd-e2e-shots")
    a = ap.parse_args()
    shots = Path(a.shots)
    shots.mkdir(parents=True, exist_ok=True)
    chrome = os.environ.get("CHROME")
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True, executable_path=chrome) if chrome else p.chromium.launch(headless=True)
        ctx = b.new_context(viewport={"width": 1400, "height": 1000})
        page = ctx.new_page()
        page.goto(a.url + "/#/setup")  # always seed a fresh pack at --pack (must be a new/empty folder)
        page.wait_for_selector(".setup")
        page.fill(".setup input", a.pack)
        page.screenshot(path=shots / "01-setup.png")
        page.get_by_role("button", name="Load the demo seed pack").click()
        expect(page.get_by_text("Drop a PDF", exact=True)).to_be_visible()
        page.screenshot(path=shots / "02-home.png")

        # Paper A -> card -> layers -> drag right (Library)
        page.set_input_files("input[type=file]", str(PDFS / "paper-a-paraphrase-contamination.pdf"))
        expect(page.get_by_role("heading", name="Methodology")).to_be_visible(timeout=60000)
        page.screenshot(path=shots / "03-card-summary.png", full_page=True)
        page.get_by_role("button", name="Methods and setup").click()
        page.screenshot(path=shots / "04-layer1.png", full_page=True)
        page.get_by_role("tab", name="Layer 2").click()
        page.get_by_role("button", name="Tension / complicates").click()
        expect(page.locator(".layer-panel")).to_contain_text("SRC-")
        page.screenshot(path=shots / "05-layer2.png", full_page=True)
        page.get_by_role("tab", name="Layer 3").click()
        page.get_by_role("button", name="An adjacent thread not in your library").click()
        expect(page.locator(".layer-panel")).to_contain_text("Hypothesis, not evidence")
        page.screenshot(path=shots / "06-layer3.png", full_page=True)
        drag(page, 320)
        expect(page.locator(".toast").last).to_contain_text("saved to Library")
        page.screenshot(path=shots / "07-after-right-swipe.png")

        # Paper E -> Layer 2 honest empty -> drag left (Casual)
        page.set_input_files("input[type=file]", str(PDFS / "paper-e-soil-moisture-tomato.pdf"))
        expect(page.get_by_role("heading", name="Methodology")).to_be_visible(timeout=60000)
        page.get_by_role("tab", name="Layer 2").click()
        page.get_by_role("button", name="Continues / builds on").click()
        expect(page.locator(".layer-panel")).to_contain_text("No clear predecessor")
        page.screenshot(path=shots / "08-paper-e-layer2-empty.png", full_page=True)
        # Leave it unfiled: Home lists it under "Not filed yet"; reopen it from there.
        page.goto(a.url + "/#/")
        expect(page.locator(".unfiled")).to_contain_text("Soil Moisture")
        page.screenshot(path=shots / "08b-home-unfiled.png")
        page.locator(".unfiled a").first.click()
        expect(page.get_by_role("heading", name="Methodology")).to_be_visible()
        drag(page, -320)
        expect(page.locator(".toast").last).to_contain_text("saved to Casual reading")

        # Keyboard swipe: a generated two-column paper, filed with the right-arrow key.
        twocol = shots / "two-column-fixture.pdf"
        twocol.write_bytes(two_column_pdf_bytes())
        page.set_input_files("input[type=file]", str(twocol))
        expect(page.get_by_role("heading", name="Methodology")).to_be_visible(timeout=60000)
        page.locator("article.card h1").click()  # focus the page, not an input
        page.keyboard.press("ArrowRight")
        expect(page.locator(".toast").last).to_contain_text("saved to Library")

        # Digest
        page.get_by_role("button", name="Preview today's refresh").click()
        expect(page.locator(".modal-body h3")).to_contain_text("Daily refresh")
        expect(page.frame_locator("iframe.mail").locator("blockquote")).to_be_visible()
        page.screenshot(path=shots / "09-digest-preview.png")
        page.get_by_role("button", name="Close").click()
        page.get_by_role("button", name="Send now").click()
        expect(page.locator(".digest code")).to_contain_text("exports/digests/")
        page.screenshot(path=shots / "10-digest-sent.png")

        # Fresh browser context (= cleared site data): library still loads from disk
        ctx.close()
        ctx2 = b.new_context(viewport={"width": 1400, "height": 1000})
        p2 = ctx2.new_page()
        p2.goto(a.url + "/#/shelf/library")
        expect(p2.locator("table.shelf")).to_contain_text("Paraphrase-Robust")
        p2.screenshot(path=shots / "11-library-after-clear.png")
        p2.goto(a.url + "/#/shelf/casual")
        expect(p2.locator("table.shelf")).to_contain_text("Soil Moisture")
        p2.screenshot(path=shots / "12-casual-after-clear.png")
        b.close()
    print(f"E2E OK; screenshots in {shots}")


if __name__ == "__main__":
    main()
