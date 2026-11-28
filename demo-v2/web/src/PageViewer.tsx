import { api } from "./api";

export function PageViewer({ cardId, page, figureId, title, onClose }: {
  cardId: string; page?: number; figureId?: string; title?: string; onClose: () => void;
}) {
  const src = figureId ? api.figureUrl(cardId, figureId) : (page ? api.pageUrl(cardId, page) : "");
  return (
    <div className="modal-back" onClick={onClose} role="presentation">
      <div className="modal" onClick={(e) => e.stopPropagation()} role="dialog" aria-label="Source viewer">
        <header>
          <strong>{title || (figureId ? "Figure" : page ? `Page ${page}` : "Source")}</strong>
          <button type="button" className="ghost" onClick={onClose}>Close</button>
        </header>
        {src ? <img src={src} alt={title || "Source preview"} /> : <div className="placeholder">No image is available for this locator.</div>}
      </div>
    </div>
  );
}
