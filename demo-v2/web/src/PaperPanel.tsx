import { useRef, useState, type PointerEvent } from "react";
import type { Card, JobView } from "./api";
import { FileActions } from "./FileActions";
import { ProvenanceGraph } from "./ProvenanceGraph";
import { Quotes } from "./Quotes";
import { Roadmap } from "./Roadmap";
import { decideSwipe, keyToShelf, type Shelf } from "./swipe";

export function PaperPanel({
  card, job, message, error, onFile, onUndo, onPromote, onRetry, onManual, onCancel,
  onOpenSource, onSelectRelated,
}: {
  card: Card | null;
  job: JobView | null;
  message?: string | null;
  error?: string | null;
  onFile: (shelf: Shelf) => void;
  onUndo: () => void;
  onPromote: () => void;
  onRetry: () => void;
  onManual: (title: string, abstract: string) => void;
  onCancel: () => void;
  onOpenSource: (opts: { page?: number; figureId?: string; locator?: string | null }) => void;
  onSelectRelated: (id: string) => void;
}) {
  const startX = useRef<number | null>(null);
  const [dx, setDx] = useState(0);
  const swipeable = !!(card && card.kind === "job" && !card.read_only && !card.shelf && card.summary);

  function down(e: PointerEvent) {
    if (!swipeable) return;
    if ((e.target as HTMLElement).closest("button, a, input, textarea, svg")) return;
    startX.current = e.clientX;
    (e.currentTarget as HTMLElement).setPointerCapture(e.pointerId);
  }
  function move(e: PointerEvent) {
    if (startX.current == null) return;
    setDx(e.clientX - startX.current);
  }
  function up() {
    if (startX.current == null) return;
    const out = decideSwipe(dx);
    startX.current = null;
    setDx(0);
    if (out.kind === "commit") onFile(out.shelf);
  }

  return (
    <div className="panel paper" data-testid="paper-panel">
      {error && <div className="error">{error}</div>}
      {message && <div className="okmsg">{message}</div>}
      {job && job.status !== "ready" && (
        <div>
          <div className="byline">{job.filename}</div>
          <div className="stages">
            {job.stages.map((s) => <span key={s.key} className={"stage " + s.state}>{s.label}</span>)}
          </div>
          {job.error?.code === "no_extractable_text" && (
            <ManualForm onSubmit={onManual} onCancel={onCancel} />
          )}
          {job.error && job.error.code !== "no_extractable_text" && (
            <div className="error">
              {job.error.message}
              {job.error.code === "model_unavailable" && <button type="button" style={{ marginLeft: 8 }} onClick={onRetry}>Retry</button>}
              <button type="button" className="ghost" onClick={onCancel}>Dismiss</button>
            </div>
          )}
        </div>
      )}
      {!card && !job && (
        <div className="empty-right">
          <h2>Select a paper, or drop a PDF</h2>
          <p>The three-point roadmap, provenance graph and golden quotes will appear here. Everything is stored in the pack folder on this computer.</p>
        </div>
      )}
      {card && (
        <article
          className={swipeable ? "swipe-card" : undefined}
          style={swipeable ? { transform: `translateX(${dx * 0.35}px)`, transition: startX.current == null ? "transform .2s" : "none" } : undefined}
          onPointerDown={down} onPointerMove={move} onPointerUp={up} onPointerCancel={up}
          onKeyDown={(e) => { const s = keyToShelf(e.key); if (s && swipeable) onFile(s); }}
          tabIndex={swipeable ? 0 : undefined}
        >
          <div className="byline">
            {card.shelf && <span className={"badge " + card.shelf}>{card.shelf}</span>}
            {card.kind === "job" && !card.shelf && <span className="badge inbox">Unfiled</span>}
            {card.authors?.slice(0, 4).join(", ")}{card.authors && card.authors.length > 4 ? " et al." : ""}
            {card.year ? ` · ${card.year}` : ""}
            {card.src_id ? ` · ${card.src_id}` : ""}
          </div>
          <h1>{card.title}</h1>
          {card.provenance?.note && <div className="prov-note">{card.provenance.note}</div>}
          {card.summary_error && (
            <div className="warn">{card.summary_error.message} <button type="button" onClick={onRetry}>Retry</button></div>
          )}
          <FileActions card={card} onFile={onFile} onUndo={card.kind === "job" && card.shelf ? onUndo : undefined}
            onPromote={card.kind === "record" && card.shelf === "casual" ? onPromote : undefined} />
          <Roadmap card={card} onOpen={onOpenSource} />
          <ProvenanceGraph card={card} onOpen={(opts) => opts.srcId ? onSelectRelated(opts.srcId) : onOpenSource(opts)} />
          <Quotes quotes={card.quotes || []} note={card.push_note} onOpen={(page, locator) => onOpenSource({ page: page || undefined, locator })} />
        </article>
      )}
    </div>
  );
}

function ManualForm({ onSubmit, onCancel }: { onSubmit: (t: string, a: string) => void; onCancel: () => void }) {
  const [title, setTitle] = useState("");
  const [abstract, setAbstract] = useState("");
  return (
    <form className="manual" onSubmit={(e) => { e.preventDefault(); onSubmit(title, abstract); }}>
      <p className="warn">This PDF has no extractable text (OCR is not part of this demo). Paste a title and abstract, or cancel.</p>
      <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Title" required />
      <textarea value={abstract} onChange={(e) => setAbstract(e.target.value)} placeholder="Abstract (at least ~15 words)" rows={6} required />
      <div className="file-bar">
        <button type="submit" className="primary">Continue</button>
        <button type="button" className="ghost" onClick={onCancel}>Cancel</button>
      </div>
    </form>
  );
}
