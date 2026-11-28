import { useCallback, useEffect, useState } from "react";
import { api, type Health, type PackInfo } from "./api";
import { Setup } from "./Setup";
import { Studio } from "./Studio";

export function App() {
  const [health, setHealth] = useState<Health | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [settings, setSettings] = useState<any>(null);

  const refresh = useCallback(async () => {
    const h = await api.health();
    setHealth(h);
    setErr(null);
  }, []);

  useEffect(() => {
    refresh().catch((e) => setErr(e.message || String(e)));
  }, [refresh]);

  async function openPack(path: string, mode: "open" | "create" | "seed"): Promise<PackInfo> {
    const p = await api.openPack(path, mode);
    await refresh();
    return p;
  }

  async function openSettings() {
    try {
      setSettings(await api.settings());
      setSettingsOpen(true);
    } catch (e: any) {
      setErr(e.message);
    }
  }

  if (!health && !err) return <div className="setup muted">Connecting to the local agent…</div>;
  if (err && !health) {
    return (
      <div className="setup">
        <div className="panel">
          <h1>Agent not reachable</h1>
          <p className="error">{err}</p>
          <p className="muted">Start it with <code>prd-demo-v2 serve</code> and reload this page.</p>
        </div>
      </div>
    );
  }
  const packOpen = !!health?.pack.open;
  return (
    <div className="app">
      {!packOpen ? (
        <>
          <header className="chrome">
            <div className="brand"><span className="mark">PRD</span> Personal Research Dossier</div>
          </header>
          <Setup error={err || health?.pack.error} onOpen={openPack} />
        </>
      ) : (
        <Studio health={health!} onRefreshHealth={refresh} onOpenSettings={openSettings} />
      )}
      {settingsOpen && settings && (
        <div className="modal-back" onClick={() => setSettingsOpen(false)} role="presentation">
          <div className="modal settings" onClick={(e) => e.stopPropagation()} role="dialog">
            <header>
              <strong>Settings</strong>
              <button type="button" className="ghost" onClick={() => setSettingsOpen(false)}>Close</button>
            </header>
            <div className="body">
              <p className="muted small">
                Summaries run on this machine. With provider <code>auto</code>, a local Ollama model is used when
                it is running; otherwise a deterministic offline extractor is used. No API keys are stored.
                Daily push and email are not available in V2.
              </p>
              <label htmlFor="provider">Model provider</label>
              <select id="provider" value={settings.model_provider}
                onChange={(e) => setSettings({ ...settings, model_provider: e.target.value })}>
                <option value="auto">auto (Ollama if present, else offline)</option>
                <option value="offline">offline only</option>
                <option value="ollama">ollama only (no fallback)</option>
              </select>
              <label htmlFor="model">Ollama model name</label>
              <input id="model" value={settings.model_name || ""} onChange={(e) => setSettings({ ...settings, model_name: e.target.value })} />
              <div className="file-bar">
                <button type="button" className="primary" onClick={async () => {
                  await api.saveSettings({ model_provider: settings.model_provider, model_name: settings.model_name });
                  setSettingsOpen(false);
                  await refresh();
                }}>Save</button>
              </div>
              <p className="faint small">Config file: {health?.config_path}</p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
