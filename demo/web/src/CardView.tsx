import { useCallback, useEffect, useRef, useState } from "react";
import { api, Card } from "./api";
import { go, Notify } from "./App";
import { decideSwipe, keyToShelf, Shelf, SHELF_LABEL } from "./swipe";

const HEADS: [keyof NonNullable<Card["summary"]>, string][] = [
  ["methodology", "Methodology"], ["explanation", "Explanation"], ["novelty", "Overall novelty"],
];

export default function CardView({ id, notify, onChange }: { id: string; notify: Notify; onChange: () => void }) {
  const [card, setCard] = useState<Card | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [tab, setTab] = useState(1);
  const [layers, setLayers] = useState<Record<number, any>>({});
  const [open, setOpen] = useState<Record<number, string | null>>({});
  const [dx, setDx] = useState(0);
  const [confirm, setConfirm] = useState<Shelf | null>(null);
  const [peek, setPeek] = useState<Card | null>(null);
  const [busy, setBusy] = useState(false);
  const drag = useRef<{ x: number; dx: number; active: boolean } | null>(null);
  const isJob = id.startsWith("job-");

  const load = useCallback(async () => {
    try { setCard(await api.card(id)); setErr(null); } catch (e: any) { setErr(e.message); }
  }, [id]);
  useEffect(() => { load(); }, [load]);

  const loadLayer = useCallback(async (n: number) => {
    setLayers((l) => ({ ...l, [n]: { loading: true } }));
    try { const d = await api.layer(id, n); setLayers((l) => ({ ...l, [n]: d })); }
    catch (e: any) { setLayers((l) => ({ ...l, [n]: { error: { message: e.message } } })); }
  }, [id]);
  useEffect(() => { if (card && !layers[tab]) loadLayer(tab); }, [card, tab, layers, loadLayer]);

  const canSwipe = !!card && isJob && !card.read_only;

  const decide = useCallback(async (shelf: Shelf) => {
    if (!canSwipe || busy) return;
    setBusy(true); setConfirm(null);
    try {
      const r = await api.decide(id, shelf);
      onChange();
      notify({
        text: r.message, kind: "ok",
        action: { label: "Undo", run: async () => {
          try { const u = await api.undo(id); notify({ text: u.message, kind: "ok" }); onChange(); go(`/card/${id}`); }
          catch (e: any) { notify({ text: e.message, kind: "error" }); }
        } },
      });
      go("/");
    } catch (e: any) {
      notify({ text: `Not saved: ${e.message}`, kind: "error" }); setDx(0);
    } finally { setBusy(false); }
  }, [canSwipe, busy, id, notify, onChange]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const t = e.target as HTMLElement;
      if (peek || ["INPUT", "TEXTAREA", "SELECT"].includes(t.tagName)) return;
      const s = keyToShelf(e.key);
      if (s && canSwipe) { e.preventDefault(); decide(s); }
      if (e.key === "Escape") setConfirm(null);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [canSwipe, decide, peek]);

  const onPointerDown = (e: React.PointerEvent) => {
    if (!canSwipe || (e.target as HTMLElement).closest("button, a, input, textarea, .layer-panel")) return;
    drag.current = { x: e.clientX, dx: 0, active: true };
    const el = e.currentTarget as HTMLElement;
    try { el.setPointerCapture?.(e.pointerId); } catch { /* capture is a nicety, not required */ }
  };
  const onPointerMove = (e: React.PointerEvent) => {
    if (!drag.current?.active) return;
    drag.current.dx = e.clientX - drag.current.x;
    setDx(drag.current.dx);
  };
  const onPointerUp = (e: React.PointerEvent) => {
    if (!drag.current?.active) return;
    // Use the release position (ref, not render state) so a fast flick that ends before React
    // re-renders the last move still commits with the real distance.
    const finalDx = Number.isFinite(e.clientX) ? e.clientX - drag.current.x : drag.current.dx;
    drag.current = null;
    const out = decideSwipe(finalDx);
    if (out.kind === "commit") decide(out.shelf);
    else if (out.kind === "confirm") { setConfirm(out.shelf); setDx(0); }
    else setDx(0);
  };

  if (err) return <div className="panel error">{err} <button onClick={() => go("/")}>Home</button></div>;
  if (!card) return <div className="panel muted">Loading card…</div>;

  const hint = dx > 40 ? "library" : dx < -40 ? "casual" : null;
  const meta = card.layers.find((l) => l.n === tab)!;
  const data = layers[tab];

  return (
    <div className="cardpage">
      <div className={"swipe-hint left" + (hint === "casual" ? " on" : "")} style={{ visibility: canSwipe ? "visible" : "hidden" }}>← Casual reading</div>
      <article className={"card" + (canSwipe ? " swipeable" : "")}
        style={{ transform: dx ? `translateX(${dx}px) rotate(${dx / 40}deg)` : undefined }}
        onPointerDown={onPointerDown} onPointerMove={onPointerMove} onPointerUp={onPointerUp} onPointerCancel={() => { drag.current = null; setDx(0); }}>
        <header>
          {card.shelf && <span className={"badge " + card.shelf}>{card.shelf === "library" ? "Library" : "Casual reading"} · {card.src_id}</span>}
          <h1>{card.title}</h1>
          <div className="byline">
            {card.authors?.length ? card.authors.join(", ") : "Authors not detected"}{card.year ? ` · ${card.year}` : ""}
            {card.identifiers?.doi && <> · doi:{card.identifiers.doi}</>}
            {card.identifiers?.arxiv && <> · arXiv:{card.identifiers.arxiv}</>}
          </div>
        </header>

        {card.summary ? (
          <ol className="three">
            {HEADS.map(([k, label]) => (
              <li key={k}><h2>{label}</h2><p>{card.summary![k]?.text}{card.summary![k]?.locator && <span className="loc"> ({card.summary![k].locator})</span>}</p></li>
            ))}
          </ol>
        ) : (
          <div className="error">
            {card.summary_error?.message || "No AI summary for this record."}
            {isJob && <div className="row">
              <button onClick={async () => { await api.retry(id); for (let i = 0; i < 400; i++) { const v = await api.job(id); if (v.status !== "running") break; await new Promise((r) => setTimeout(r, 300)); } setLayers({}); load(); }}>Retry</button>
              <span className="small">You can still file the paper without AI text using the swipe controls.</span>
            </div>}
          </div>
        )}
        {card.provenance && <div className="prov small muted">Generated by {card.provenance.generator}{card.provenance.prompt_id ? ` · prompt ${card.provenance.prompt_id}` : ""}{card.provenance.note ? ` · ${card.provenance.note}` : ""}</div>}

        <nav className="tabs" role="tablist">
          {card.layers.map((l) => (
            <button key={l.n} role="tab" aria-selected={tab === l.n} className={tab === l.n ? "active" : ""} onClick={() => setTab(l.n)}>
              Layer {l.n} — {l.title}{l.premium && <span className="badge premium">{card.premium_unlocked ? "Premium" : "Premium · locked"}</span>}
            </button>
          ))}
        </nav>
        <div className="layer">
          {data?.locked ? <div className="locked">🔒 {data.message}</div> : <>
            {meta.slots.map((title, i) => {
              const key = (data?.slots?.[i]?.key) ?? String(i);
              const isOpen = open[tab] === key;
              return (
                <div key={title} className="option">
                  <button className={"option-row" + (isOpen ? " open" : "")} onClick={() => setOpen({ ...open, [tab]: isOpen ? null : key })}>
                    <span className="num">{i + 1}</span>{title}<span className="chev">{isOpen ? "▾" : "▸"}</span>
                  </button>
                  {isOpen && <div className="layer-panel">
                    {!data || data.loading ? <span className="muted">Loading…</span> :
                      data.error ? <span className="error">{data.error.message} <button onClick={() => loadLayer(tab)}>Retry</button></span> :
                      <SlotBody n={tab} slot={data.slots[i]} onPeek={async (sid) => { try { setPeek(await api.record(sid)); } catch (e: any) { notify({ text: e.message, kind: "error" }); } }} />}
                    <button className="link" onClick={() => setOpen({ ...open, [tab]: null })}>Collapse</button>
                  </div>}
                </div>
              );
            })}
            {data?.note && <p className="small muted">{data.note} {data.generator && `(${data.generator})`}</p>}
          </>}
        </div>
      </article>
      <div className={"swipe-hint right" + (hint === "library" ? " on" : "")} style={{ visibility: canSwipe ? "visible" : "hidden" }}>Add to library →</div>

      {canSwipe && (
        <div className="decide">
          {confirm ? (
            <div className="confirm">Short drag detected. {confirm === "library" ? "Add to library" : "Keep as casual reading"}?
              <button className="primary" onClick={() => decide(confirm)}>Yes</button>
              <button onClick={() => setConfirm(null)}>No</button></div>
          ) : <>
            <button className="secondary" disabled={busy} onClick={() => decide("casual")}>← Casual reading</button>
            <span className="small muted">drag the card left/right, use the arrow keys, or click</span>
            <button className="primary" disabled={busy} onClick={() => decide("library")}>Add to library →</button>
          </>}
        </div>
      )}
      {!isJob && card.kind === "record" && (
        <div className="decide">
          <span className="small muted">Filed record (read-only) · <code>{card.path}</code></span>
          {card.shelf === "casual" && <button className="primary" onClick={async () => {
            try { const r = await api.promote(card.id); notify({ text: r.message, kind: "ok" }); onChange(); setLayers({}); load(); }
            catch (e: any) { notify({ text: e.message, kind: "error" }); }
          }}>Move to library</button>}
          <button onClick={() => history.back()}>Back</button>
        </div>
      )}

      {peek && (
        <div className="modal" role="dialog" aria-label="Library record" onClick={() => setPeek(null)}>
          <div className="modal-body" onClick={(e) => e.stopPropagation()}>
            <span className={"badge " + peek.shelf}>{peek.src_id} · {peek.shelf}</span>
            <h3>{peek.title} {peek.year ? `(${peek.year})` : ""}</h3>
            {peek.summary && HEADS.map(([k, label]) => <p key={k}><b>{label}.</b> {peek.summary![k]?.text}</p>)}
            <p className="small muted"><code>{peek.path}</code> (read-only peek)</p>
            <button onClick={() => setPeek(null)}>Back</button>
          </div>
        </div>
      )}
    </div>
  );
}

function SlotBody({ n, slot, onPeek }: { n: number; slot: any; onPeek: (id: string) => void }) {
  if (!slot) return <span className="muted">Nothing here.</span>;
  if (n === 1) return (
    <ul>{slot.items.map((it: any, i: number) => (
      <li key={i}>{it.text}{it.locator && <span className="loc"> ({it.locator})</span>}{!it.grounded && <span className="badge warnb">ungrounded</span>}</li>
    ))}</ul>
  );
  if (n === 2) return slot.items.length === 0 ? <p className="empty">{slot.empty}</p> : (
    <ul>{slot.items.map((it: any) => (
      <li key={it.src_id}>
        <button className="link srcid" onClick={() => onPeek(it.src_id)}>{it.src_id}</button> <b>{it.title}</b>{it.year ? ` (${it.year})` : ""}
        <span className="badge rel">{it.rel} · {it.status}</span>
        <div className="small">{it.rationale}</div>
        {it.evidence && <blockquote className="small">“{it.evidence.quote}” {it.evidence.locator && <span className="loc">({it.evidence.locator})</span>}</blockquote>}
      </li>
    ))}</ul>
  );
  return (
    <div>
      <span className="badge hyp">{slot.label}</span>
      <p>{slot.text}</p>
      {slot.citations?.length > 0 && <div className="small">Starting points <span className="badge warnb">{slot.citation_label}</span>
        <ul>{slot.citations.map((c: string) => <li key={c}>{c}</li>)}</ul></div>}
    </div>
  );
}
