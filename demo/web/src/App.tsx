import { ReactElement, useCallback, useEffect, useState } from "react";
import { api, Health } from "./api";
import Setup from "./Setup";
import Home from "./Home";
import CardView from "./CardView";
import ShelfView from "./ShelfView";
import SettingsView from "./SettingsView";

export type Toast = { id: number; text: string; kind: "ok" | "warn" | "error"; action?: { label: string; run: () => void }; ttl?: number };
export type Notify = (t: Omit<Toast, "id">) => void;

function useHashRoute(): string[] {
  const [hash, setHash] = useState(window.location.hash);
  useEffect(() => {
    const on = () => setHash(window.location.hash);
    window.addEventListener("hashchange", on);
    return () => window.removeEventListener("hashchange", on);
  }, []);
  return hash.replace(/^#\/?/, "").split("/").filter(Boolean);
}

export const go = (path: string) => { window.location.hash = path; };

export default function App() {
  const route = useHashRoute();
  const [health, setHealth] = useState<Health | null>(null);
  const [agentDown, setAgentDown] = useState<string | null>(null);
  const [toasts, setToasts] = useState<Toast[]>([]);

  const refresh = useCallback(async () => {
    try { setHealth(await api.health()); setAgentDown(null); }
    catch (e: any) { setAgentDown(e.message); }
  }, []);
  useEffect(() => { refresh(); }, [refresh, route.join("/")]);

  const notify: Notify = useCallback((t) => {
    const id = Date.now() + Math.random();
    setToasts((ts) => [...ts, { ...t, id }]);
    setTimeout(() => setToasts((ts) => ts.filter((x) => x.id !== id)), t.ttl ?? (t.action ? 8000 : 6000));
  }, []);

  const pack = health?.pack;
  let page: ReactElement;
  if (agentDown) page = <div className="panel error">{agentDown}</div>;
  else if (!health) page = <div className="panel muted">Connecting to the local agent…</div>;
  else if (route[0] === "settings") page = <SettingsView health={health} notify={notify} onSaved={refresh} />;
  else if (!pack?.open || route[0] === "setup") page = <Setup health={health} onOpened={() => { refresh(); go("/"); }} />;
  else if (route[0] === "card" && route[1]) page = <CardView key={route[1]} id={route[1]} notify={notify} onChange={refresh} />;
  else if (route[0] === "record" && route[1]) page = <CardView key={route[1]} id={route[1]} notify={notify} onChange={refresh} />;
  else if (route[0] === "shelf" && route[1]) page = <ShelfView key={route[1]} shelf={route[1] as any} notify={notify} onChange={refresh} />;
  else page = <Home health={health} notify={notify} onChange={refresh} />;

  return (
    <div className="app">
      <header className="top">
        <a className="brand" href="#/">Personal Research Dossier <span className="tag">local demo</span></a>
        <nav>
          {pack?.open && <>
            <a href="#/shelf/library">Library ({pack.counts?.library ?? 0})</a>
            <a href="#/shelf/casual">Casual reading ({pack.counts?.casual ?? 0})</a>
          </>}
          <a href="#/settings">Settings</a>
        </nav>
      </header>
      <main>{page}</main>
      <footer className="foot">
        <span title="System of record: ordinary files on this computer">
          📁 Pack: <code>{pack?.path || "not chosen"}</code>
        </span>
        {pack?.open && <>
          <button className="link" onClick={async () => { const r = await api.reveal(); notify({ text: r.message, kind: r.ok ? "ok" : "warn" }); }}>Reveal pack in folder</button>
          <button className="link" onClick={async () => { await api.reloadPack(); await refresh(); notify({ text: "Pack re-read from disk.", kind: "ok" }); }}>Reload pack</button>
        </>}
        <span className={"model " + (health?.model.reachable && health.model.model_present ? "up" : "down")} title={health?.model.message}>
          Model: {health ? (health.model.provider === "offline" ? "offline extractive" :
            health.model.reachable && health.model.model_present ? "Ollama (local)" :
            health.model.provider === "auto" ? "Ollama down → offline fallback" : "Ollama unavailable") : "…"}
        </span>
        <span className="muted">The page is only an entry point; nothing durable is stored in the browser.</span>
      </footer>
      <div className="toasts" role="status" aria-live="polite">
        {toasts.map((t) => (
          <div key={t.id} className={"toast " + t.kind}>
            <span>{t.text}</span>
            {t.action && <button onClick={() => { t.action!.run(); setToasts((ts) => ts.filter((x) => x.id !== t.id)); }}>{t.action.label}</button>}
          </div>
        ))}
      </div>
    </div>
  );
}
