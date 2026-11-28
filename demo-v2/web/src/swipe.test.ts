import { describe, expect, it } from "vitest";
import { decideSwipe, keyToShelf } from "./swipe";

describe("swipe / file action", () => {
  it("commits right to library and left to casual", () => {
    expect(decideSwipe(200)).toEqual({ kind: "commit", shelf: "library" });
    expect(decideSwipe(-200)).toEqual({ kind: "commit", shelf: "casual" });
  });
  it("asks for confirmation on a short drag", () => {
    expect(decideSwipe(50).kind).toBe("confirm");
    expect(decideSwipe(10).kind).toBe("cancel");
  });
  it("maps arrow keys", () => {
    expect(keyToShelf("ArrowRight")).toBe("library");
    expect(keyToShelf("ArrowLeft")).toBe("casual");
    expect(keyToShelf("Enter")).toBeNull();
  });
});
