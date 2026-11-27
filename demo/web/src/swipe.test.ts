import { describe, expect, it } from "vitest";
import { decideSwipe, keyToShelf } from "./swipe";

describe("decideSwipe", () => {
  it("right drag past threshold adds to library", () => {
    expect(decideSwipe(200)).toEqual({ kind: "commit", shelf: "library" });
  });
  it("left drag past threshold keeps as casual", () => {
    expect(decideSwipe(-180)).toEqual({ kind: "commit", shelf: "casual" });
  });
  it("short drags ask for confirmation", () => {
    expect(decideSwipe(60)).toEqual({ kind: "confirm", shelf: "library" });
    expect(decideSwipe(-60)).toEqual({ kind: "confirm", shelf: "casual" });
  });
  it("tiny movement is ignored", () => {
    expect(decideSwipe(10)).toEqual({ kind: "cancel" });
  });
});

describe("keyToShelf", () => {
  it("maps arrows", () => {
    expect(keyToShelf("ArrowRight")).toBe("library");
    expect(keyToShelf("ArrowLeft")).toBe("casual");
    expect(keyToShelf("Enter")).toBeNull();
  });
});
