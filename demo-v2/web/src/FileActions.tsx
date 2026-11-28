import { useState } from "react";
import type { Card } from "./api";
import { SHELF_LABEL, type Shelf } from "./swipe";

export function FileActions({ card, busy, onFile, onUndo, onPromote }: {
  card: Card;
  busy?: boolean;
  onFile: (shelf: Shelf) => void;
  onUndo?: () => void;
  onPromote?: () => void;
}) {
  const [confirm, setConfirm] = useState<Shelf | null>(null);
  if (card.kind === "job" && card.shelf && card.src_id) {
    return (
      <div className="file-bar">
        <span className="okmsg" style={{ margin: 0 }}>Filed to {SHELF_LABEL[card.shelf as Shelf]} as {card.src_id}.</span>
        {onUndo && <button type="button" onClick={onUndo} disabled={busy}>Undo</button>}
      </div>
    );
  }
  if (card.kind === "record" && card.shelf === "casual" && onPromote) {
    return (
      <div className="file-bar">
        <button type="button" className="lib" onClick={onPromote} disabled={busy}>Move to library</button>
      </div>
    );
  }
  if (card.kind !== "job" || card.read_only) return null;
  return (
    <div className="file-bar" data-testid="file-actions">
      {confirm ? (
        <>
          <span className="muted">File to {SHELF_LABEL[confirm]}?</span>
          <button type="button" className="primary" disabled={busy} onClick={() => { onFile(confirm); setConfirm(null); }}>Confirm</button>
          <button type="button" className="ghost" onClick={() => setConfirm(null)}>Cancel</button>
        </>
      ) : (
        <>
          <button type="button" className="cas" disabled={busy} onClick={() => onFile("casual")}>Keep as casual</button>
          <button type="button" className="lib primary" disabled={busy} onClick={() => onFile("library")}>Add to library</button>
          <span className="faint small">or swipe the card: left casual, right library</span>
        </>
      )}
    </div>
  );
}
