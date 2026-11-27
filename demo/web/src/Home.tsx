import { useEffect, useRef, useState } from "react";
import { api, Health, JobView, UnfiledJob } from "./api";
import { go, Notify } from "./App";

export default function Home({ health, notify, onChange }: { health: Health; notify: Notify; onChange: () => void }) {
  const drop = useRef<HTMLDivElement>(null);
  const fileInput = useRef<HTMLInputElement>(null);
  const [over, setOver] = useState(false);
  const [job, setJob] = useState<JobView | null>(null);
  const [path, setPath] = useState("");
  const [manual, setManual] = useState({ title: "", abstract: "" });
  const [err, setErr] = useState<string | null>(null);
  const counts = health.pack.counts || { library: 0, casual: 0 };

  const [unfiled, setUnfiled] = useState<UnfiledJob[]>([]);

  useEffect(() => { drop.current?.focus(); }, []);
  // Cards read but not yet swiped (kept in the agent's cache, so they survive a restart).
  useEffect(() => { api.jobs().then((r) => setUnfiled(r.items)).catch(() => setUnfiled([])); }, [health]);

  const poll = async (id: string) => {
    for (let i = 0; i < 1200; i++) {
      const v = await api.job(id);
      setJob(v);
      if (v.status === "ready") { go(`/card/${id}`); return; }
      if (v.status === "error" && v.error?.code === "model_unavailable") { go(`/card/${id}`); return; }
      if (v.status !== "running" && v.status !== "queued") return;
      await new Promise((r) => setTimeout(r, 250));
    }
  };
  const start = async (p: Promise<{ job_id: string }>) => {
    setErr(null); setJob(null);
    try { const { job_id } = await p; await poll(job_id); }
    catch (e: any) { setErr(e.message); }
  };
  const onFiles = (files: FileList | null) => { if (files && files[0]) start(api.ingestFile(files[0])); };

  return (
    <div className="home">
      <aside className="shelves">
        <a href="#/shelf/library" className="shelfcount lib"><b>{counts.library}</b> Library</a>
        <a href="#/shelf/casual" className="shelfcount cas"><b>{counts.casual}</b> Casual reading</a>
        <p className="muted small">EndNote or Zotero stays your bibliography of record; this folder is the evidence layer.
          (EndNote/Zotero sync is not part of this demo.)</p>
      </aside>

      <section className="center">
        <div ref={drop} tabIndex={0} role="button" aria-label="Drop a PDF, or choose a file"
          className={"dropzone" + (over ? " over" : "")}
          onDragOver={(e) => { e.preventDefault(); setOver(true); }}
          onDragLeave={() => setOver(false)}
          onDrop={(e) => { e.preventDefault(); setOver(false); onFiles(e.dataTransfer.files); }}
          onClick={() => fileInput.current?.click()}
          onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); fileInput.current?.click(); } }}>
          <div className="big">Drop a PDF</div>
          <div>or choose a file already on this computer</div>
          <input ref={fileInput} type="file" accept="application/pdf,.pdf" hidden onChange={(e) => onFiles(e.target.files)} />
        </div>
        <form className="row pathrow" onSubmit={(e) => { e.preventDefault(); if (path) start(api.ingestPath(path)); }}>
          <input value={path} onChange={(e) => setPath(e.target.value)} placeholder="…or an absolute path, e.g. /home/you/papers/paper.pdf" />
          <button disabled={!path}>Read</button>
        </form>

        {job && (
          <div className="progress panel">
            <div className="stages">
              {job.stages.map((s) => <span key={s.key} className={"stage " + s.state}>{s.state === "done" ? "✓ " : s.state === "failed" ? "✗ " : ""}{s.label}</span>)}
            </div>
            {job.meta && <div className="meta"><b>{job.meta.title}</b>{job.meta.year ? ` (${job.meta.year})` : ""}{job.meta.authors?.length ? ` — ${job.meta.authors.join(", ")}` : ""}</div>}
            {job.status === "duplicate" && job.duplicate_of && (
              <div className="warn">{job.error?.message} <button onClick={() => go(`/record/${job.duplicate_of}`)}>Open {job.duplicate_of}</button></div>
            )}
            {job.status === "error" && job.error && job.error.code !== "model_unavailable" && (
              <div className="error">
                {job.error.message}
                {job.error.code === "no_extractable_text" && (
                  <form className="manual" onSubmit={async (e) => {
                    e.preventDefault();
                    try { await api.manual(job.id, manual.title, manual.abstract); await poll(job.id); }
                    catch (er: any) { setErr(er.message); }
                  }}>
                    <input placeholder="Title" value={manual.title} onChange={(e) => setManual({ ...manual, title: e.target.value })} />
                    <textarea placeholder="Paste the abstract" rows={4} value={manual.abstract} onChange={(e) => setManual({ ...manual, abstract: e.target.value })} />
                    <div className="row"><button className="primary">Summarize pasted text</button>
                      <button type="button" onClick={() => { api.cancel(job.id); setJob(null); }}>Cancel</button></div>
                  </form>
                )}
              </div>
            )}
          </div>
        )}
        {err && <div className="error">{err}</div>}
        {unfiled.length > 0 && (
          <div className="panel unfiled">
            <b>Not filed yet</b> <span className="small muted">— read but not swiped; kept across restarts until you decide</span>
            <ul>{unfiled.map((u) => (
              <li key={u.id}><a href={`#/card/${u.id}`}>{u.title}</a>{u.year ? ` (${u.year})` : ""}
                {u.status === "error" && <span className="badge warnb">no AI text</span>}</li>
            ))}</ul>
          </div>
        )}
      </section>

      <DigestStrip health={health} notify={notify} onChange={onChange} />
    </div>
  );
}

function DigestStrip({ health, notify, onChange }: { health: Health; notify: Notify; onChange: () => void }) {
  const [preview, setPreview] = useState<any | null>(null);
  const [busy, setBusy] = useState(false);
  const [last, setLast] = useState<any | null>(null);
  const unlocked = health.premium_unlocked;
  return (
    <aside className="digest">
      <div className="digest-head">
        <b>Daily refresh</b>
        <span className="badge premium">{unlocked ? "Premium — unlocked for this demo" : "Premium — locked"}</span>
      </div>
      {!unlocked ? <p className="muted small">Paid feature. Turn on demo_unlock_premium in Settings (no payment in this demo).</p> : <>
        <p className="small muted">A short quote-like hook from one Library paper. Only the short digest leaves the agent (as an .eml file and, if running, to a localhost catcher) — never the PDF or the pack.</p>
        <div className="row">
          <button onClick={async () => setPreview(await api.digestPreview())}>Preview today's refresh</button>
          <button className="primary" disabled={busy} onClick={async () => {
            setBusy(true);
            try {
              const r = await api.digestSend(); setLast(r); onChange();
              notify({ text: r.message, kind: r.ok ? (r.smtp?.delivered || !r.smtp?.attempted ? "ok" : "warn") : "error", ttl: 10000 });
            } catch (e: any) { notify({ text: e.message, kind: "error" }); }
            finally { setBusy(false); }
          }}>Send now</button>
        </div>
        {last && <div className={"small " + (last.ok ? (last.smtp?.delivered ? "okmsg" : "warn") : "error")}>
          {last.message}{last.eml_path && <><br /><code>{last.eml_path}</code></>}</div>}
      </>}
      {preview && (
        <div className="modal" role="dialog" aria-label="Digest preview" onClick={() => setPreview(null)}>
          <div className="modal-body" onClick={(e) => e.stopPropagation()}>
            {preview.locked ? <p>{preview.message}</p> : preview.empty ? <p className="warn">{preview.message}</p> : <>
              <div className="small muted">To: {preview.to} · From: {preview.from} · Preview only — nothing is sent.</div>
              <h3>{preview.subject}</h3>
              <iframe title="digest html" className="mail" srcDoc={preview.html} sandbox="" />
              <details><summary className="small">Plain-text part</summary><pre className="mailtext">{preview.text}</pre></details>
            </>}
            <button onClick={() => setPreview(null)}>Close</button>
          </div>
        </div>
      )}
    </aside>
  );
}
