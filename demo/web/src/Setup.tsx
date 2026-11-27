import { useState } from "react";
import { api, Health } from "./api";

export default function Setup({ health, onOpened }: { health: Health; onOpened: () => void }) {
  const [path, setPath] = useState(health.pack.path || "");
  const [err, setErr] = useState<string | null>(health.pack.error || null);
  const [busy, setBusy] = useState(false);
  const run = async (mode: "open" | "create" | "seed") => {
    setBusy(true); setErr(null);
    try { await api.openPack(path, mode); onOpened(); }
    catch (e: any) { setErr(e.message); }
    finally { setBusy(false); }
  };
  return (
    <section className="panel setup">
      <h1>This dossier lives in a folder on this computer.</h1>
      <p>Records are ordinary Markdown and YAML files. This web page is only an entry point — you can
        copy, back up or delete the folder like any other.</p>
      <label>Pack folder (absolute path)
        <input value={path} onChange={(e) => setPath(e.target.value)} placeholder="/home/you/Research/my-dossier" autoFocus />
      </label>
      <div className="row">
        <button className="primary" disabled={busy || !path} onClick={() => run("seed")}>Load the demo seed pack</button>
        <button disabled={busy || !path} onClick={() => run("create")}>Create an empty pack</button>
        <button disabled={busy || !path} onClick={() => run("open")}>Open existing pack</button>
      </div>
      <p className="muted small">The demo seed copies four library papers on LLM benchmark contamination (Markdown only, no PDFs) into the folder. Use an empty or new folder.</p>
      {err && <div className="error">{err}</div>}
      <p className={"small " + (health.model.reachable ? "" : "muted")}>Model health: {health.model.message} (does not block opening the pack)</p>
    </section>
  );
}
