import { useEffect, useState } from "react";
import { api, Health } from "./api";
import { Notify } from "./App";

export default function SettingsView({ health, notify, onSaved }: { health: Health; notify: Notify; onSaved: () => void }) {
  const [s, setS] = useState<any | null>(null);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => { api.settings().then(setS).catch((e) => setErr(e.message)); }, []);
  if (!s) return <div className="panel">{err || "Loading…"}</div>;
  const set = (k: string, v: any) => setS({ ...s, [k]: v });
  const save = async () => {
    try { setS(await api.saveSettings(s)); setErr(null); notify({ text: "Settings saved.", kind: "ok" }); onSaved(); }
    catch (e: any) { setErr(e.message); }
  };
  return (
    <section className="panel settings">
      <h1>Settings</h1>
      <p className="small muted">Machine-local config: <code>{health.config_path}</code> (never inside the pack, no secrets). Cache: <code>{health.cache_dir}</code> (safe to delete).</p>
      <fieldset><legend>Pack</legend>
        <div>Current pack: <code>{health.pack.path || "none"}</code> · <a href="#/setup">Open / create another pack</a></div>
      </fieldset>
      <fieldset><legend>Model (local only)</legend>
        <label>Provider
          <select value={s.model_provider} onChange={(e) => set("model_provider", e.target.value)}>
            <option value="auto">auto — Ollama if reachable, else offline extractive fallback</option>
            <option value="ollama">ollama — Ollama only (outage = diagnostic + Retry)</option>
            <option value="offline">offline — never call a model</option>
          </select></label>
        <label>Ollama URL (localhost only)<input value={s.ollama_url} onChange={(e) => set("ollama_url", e.target.value)} /></label>
        <label>Model name<input value={s.model_name} onChange={(e) => set("model_name", e.target.value)} /></label>
        <p className="small muted">{health.model.message}</p>
        <p className="small muted">Remote (OpenAI-compatible) endpoint: <i>stub in round 1</i> — would require an explicit "paper text will leave this machine" acknowledgement.</p>
      </fieldset>
      <fieldset><legend>Daily refresh mail (localhost catcher only)</legend>
        <label className="check"><input type="checkbox" checked={s.smtp_enabled} onChange={(e) => set("smtp_enabled", e.target.checked)} /> Also hand the message to a local SMTP catcher (e.g. Mailpit)</label>
        <label>SMTP host<input value={s.smtp_host} onChange={(e) => set("smtp_host", e.target.value)} /></label>
        <label>SMTP port<input type="number" value={s.smtp_port} onChange={(e) => set("smtp_port", Number(e.target.value))} /></label>
        <label>To<input value={s.digest_to} onChange={(e) => set("digest_to", e.target.value)} /></label>
        <label>Digest time (runs only while the agent is open)<input value={s.digest_time} onChange={(e) => set("digest_time", e.target.value)} /></label>
        <label className="check"><input type="checkbox" checked={s.schedule_enabled} onChange={(e) => set("schedule_enabled", e.target.checked)} /> Scheduled daily send</label>
      </fieldset>
      <fieldset><legend>Business model</legend>
        <label className="check"><input type="checkbox" checked={s.demo_unlock_premium} onChange={(e) => set("demo_unlock_premium", e.target.checked)} /> demo_unlock_premium — unlock paid features (Layers 2–3, daily refresh) for this demo. No payment, card or account.</label>
      </fieldset>
      {err && <div className="error">{err}</div>}
      <button className="primary" onClick={save}>Save</button>
    </section>
  );
}
