// @vitest-environment jsdom
// Component-level pointer-drag test: real PointerEvents dispatched on the rendered card (jsdom),
// with the agent API mocked. Complements the pure-logic tests in swipe.test.ts.
import { act } from "react";
import { createRoot, Root } from "react-dom/client";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const decide = vi.fn();
vi.mock("./api", () => ({
  api: {
    card: vi.fn(async (id: string) => ({
      id, kind: "job", status: "ready", read_only: false, title: "Paper A", authors: ["Lin Okafor"],
      year: 2025, identifiers: {}, filename: "a.pdf", provenance: null, summary_error: null,
      shelf: null, src_id: null, premium_unlocked: true,
      summary: {
        methodology: { text: "M.", locator: "p. 1" }, explanation: { text: "E.", locator: "p. 2" },
        novelty: { text: "N.", locator: "p. 1" },
      },
      layers: [{ n: 1, key: "paper", title: "This paper", premium: false, slots: ["a", "b", "c"] }],
    })),
    layer: vi.fn(async () => ({ slots: [] })),
    decide: (...a: unknown[]) => decide(...a),
    undo: vi.fn(),
    promote: vi.fn(),
    retry: vi.fn(),
    job: vi.fn(),
  },
}));
vi.mock("./App", () => ({ go: vi.fn() }));

import CardView from "./CardView";

(globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
let host: HTMLDivElement;
let root: Root;

async function mount() {
  host = document.createElement("div");
  document.body.appendChild(host);
  root = createRoot(host);
  await act(async () => { root.render(<CardView id="job-test" notify={() => {}} onChange={() => {}} />); });
  await act(async () => { await new Promise((r) => setTimeout(r, 0)); });
  const card = host.querySelector("article.card") as HTMLElement;
  expect(card).toBeTruthy();
  expect(card.className).toContain("swipeable");
  return card;
}

function pointer(el: Element, type: string, clientX: number) {
  el.dispatchEvent(new PointerEvent(type, { bubbles: true, cancelable: true, clientX, clientY: 200, pointerId: 1, button: 0 }));
}

async function drag(el: HTMLElement, from: number, to: number) {
  await act(async () => { pointer(el, "pointerdown", from); });
  // several moves, like a real drag
  for (let i = 1; i <= 4; i++) {
    await act(async () => { pointer(el, "pointermove", from + ((to - from) * i) / 4); });
  }
  await act(async () => { pointer(el, "pointerup", to); });
  await act(async () => { await new Promise((r) => setTimeout(r, 0)); });
}

beforeEach(() => {
  decide.mockReset();
  decide.mockResolvedValue({ ok: true, src_id: "SRC-0005", path: "/p", message: "saved" });
});
afterEach(() => { act(() => root.unmount()); host.remove(); });

describe("CardView pointer drag", () => {
  it("a long right drag files to the library", async () => {
    const card = await mount();
    await drag(card, 100, 320);
    expect(decide).toHaveBeenCalledWith("job-test", "library");
  });

  it("a long left drag keeps as casual reading", async () => {
    const card = await mount();
    await drag(card, 400, 200);
    expect(decide).toHaveBeenCalledWith("job-test", "casual");
  });

  it("a short drag asks for confirmation and does not file", async () => {
    const card = await mount();
    await drag(card, 100, 170);
    expect(decide).not.toHaveBeenCalled();
    expect(host.querySelector(".confirm")?.textContent).toContain("Add to library");
  });

  it("the card follows the pointer while dragging", async () => {
    const card = await mount();
    await act(async () => { pointer(card, "pointerdown", 100); });
    await act(async () => { pointer(card, "pointermove", 160); });
    expect(card.style.transform).toContain("translateX(60px)");
    await act(async () => { pointer(card, "pointerup", 100); });
    expect(decide).not.toHaveBeenCalled();
  });

  it("drags that start on a button are ignored (clicks stay clicks)", async () => {
    const card = await mount();
    const tab = card.querySelector("button") as HTMLElement;
    await act(async () => { pointer(tab, "pointerdown", 100); });
    await act(async () => { pointer(card, "pointermove", 400); });
    await act(async () => { pointer(card, "pointerup", 400); });
    expect(decide).not.toHaveBeenCalled();
  });

  it("arrow keys file the card", async () => {
    await mount();
    await act(async () => { window.dispatchEvent(new KeyboardEvent("keydown", { key: "ArrowLeft", bubbles: true })); });
    expect(decide).toHaveBeenCalledWith("job-test", "casual");
  });
});
