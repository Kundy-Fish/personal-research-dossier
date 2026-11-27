// Pure swipe decision logic (unit-tested in swipe.test.ts).
// Right = Add to library, Left = Keep as casual reading.
export type Shelf = "library" | "casual";
export type SwipeOutcome =
  | { kind: "commit"; shelf: Shelf }
  | { kind: "confirm"; shelf: Shelf } // short, possibly accidental drag: ask first
  | { kind: "cancel" };

export const COMMIT_PX = 120;
export const CONFIRM_PX = 40;

export function decideSwipe(dx: number, commitPx = COMMIT_PX, confirmPx = CONFIRM_PX): SwipeOutcome {
  const shelf: Shelf = dx > 0 ? "library" : "casual";
  const d = Math.abs(dx);
  if (d >= commitPx) return { kind: "commit", shelf };
  if (d >= confirmPx) return { kind: "confirm", shelf };
  return { kind: "cancel" };
}

export function keyToShelf(key: string): Shelf | null {
  if (key === "ArrowRight") return "library";
  if (key === "ArrowLeft") return "casual";
  return null;
}

export const SHELF_LABEL: Record<Shelf, string> = { library: "Library", casual: "Casual reading" };
