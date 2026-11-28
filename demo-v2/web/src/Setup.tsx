import { useState } from "react";
import type { PackInfo } from "./api";

export function Setup({ error, onOpen }: {
  error?: string | null;
  onOpen: (path: string, mode: "open" | "create" | "seed") => Promise<PackInfo>;
}) {
  const [path, setPath] = useState("");
  const [busy, setBusy] = useState(false);
  const [local, setLocal] = useState<string | null>(null);

  async function go(mode: "open" | "create" | "seed") {
    setBusy(true); setLocal(null);
    try {
      await onOpen(path.trim(), mode);
    } catch (e: any) {
      setLocal(e.message || String(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="setup">
      <div className="panel">
        <div className="tag">Demo V2</div>
        <h1>Open a research dossier</h1>
        <p className="muted">
          The pack folder on this computer is the only source of truth. The page is just an entry point.
          Start from the shipped seed (four library papers on LLM evaluation and benchmark leakage), or open a folder you already have.
        </p>
        {(error || local) && <div className="error">{local || error}</div>}
        <label htmlFor="pack-path">Absolute folder path</label>
        <input id="pack-path" value={path} onChange={(e) => setPath(e.target.value)}
          placeholder="/home/you/research/my-pack" autoComplete="off" />
        <div className="row">
          <button type="button" className="primary" disabled={busy || !path.trim()} onClick={() => go("seed")}>
            Create from demo seed
          </button>
          <button type="button" disabled={busy || !path.trim()} onClick={() => go("create")}>Empty pack</button>
          <button type="button" disabled={busy || !path.trim()} onClick={() => go("open")}>Open existing</button>
        </div>
      </div>
    </div>
  );
}
