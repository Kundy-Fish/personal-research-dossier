import { useEffect, useState } from "react";
import { api } from "./api";
import { Notify } from "./App";

export default function ShelfView({ shelf, notify, onChange }: { shelf: "library" | "casual"; notify: Notify; onChange: () => void }) {
  const [items, setItems] = useState<any[] | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const load = async () => { try { setItems((await api.shelf(shelf)).items); } catch (e: any) { setErr(e.message); } };
  useEffect(() => { load(); }, [shelf]);
  return (
    <section className="panel">
      <div className="row between">
        <h1>{shelf === "library" ? "Library" : "Casual reading"}</h1>
        <button onClick={async () => { await api.reloadPack(); onChange(); load(); notify({ text: "Pack re-read from disk.", kind: "ok" }); }}>Reload pack</button>
      </div>
      <p className="muted small">{shelf === "library"
        ? "Right-swiped papers (tag shelf/library). Used for Layer 2 connections and the daily refresh."
        : "Left-swiped papers (tag shelf/casual). Kept, not deleted; not used for connections or the digest until moved to the library."}</p>
      {err && <div className="error">{err}</div>}
      {items && items.length === 0 && <p className="empty">Nothing on this shelf yet.</p>}
      {items && items.length > 0 && (
        <table className="shelf">
          <thead><tr><th>Year</th><th>Title</th><th>ID</th><th>3-point summary</th></tr></thead>
          <tbody>{items.map((r) => (
            <tr key={r.id} onClick={() => { window.location.hash = `/record/${r.id}`; }}>
              <td>{r.year ?? "—"}</td><td>{r.title}</td><td><code>{r.id}</code></td><td>{r.has_summary ? "✓" : "—"}</td>
            </tr>))}
          </tbody>
        </table>
      )}
    </section>
  );
}
