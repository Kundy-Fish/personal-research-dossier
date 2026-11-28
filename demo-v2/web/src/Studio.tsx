import { useCallback, useEffect, useState } from "react";
import { api, ApiError, type Card, type CitationGraph, type Health, type Identity, type JobView, type PackInfo, type ShelfItem, type UnfiledJob } from "./api";
import { CitationGraph as GraphView } from "./CitationGraph";
import { IdentityBar } from "./IdentityBar";
import { LiteratureList } from "./LiteratureList";
import { PageViewer } from "./PageViewer";
import { PaperPanel } from "./PaperPanel";
import type { Shelf } from "./swipe";

export function Studio({ health, onRefreshHealth, onOpenSettings }: {
  health: Health;
  onRefreshHealth: () => Promise<void>;
  onOpenSettings: () => void;
}) {
  const [library, setLibrary] = useState<ShelfItem[]>([]);
  const [casual, setCasual] = useState<ShelfItem[]>([]);
  const [inbox, setInbox] = useState<UnfiledJob[]>([]);
  const [graph, setGraph] = useState<CitationGraph | null>(null);
  const [identity, setIdentity] = useState<Identity | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [card, setCard] = useState<Card | null>(null);
  const [job, setJob] = useState<JobView | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [dragging, setDragging] = useState(false);
  const [viewer, setViewer] = useState<{ page?: number; figureId?: string; title?: string } | null>(null);

  const pack: PackInfo = health.pack;

  const refreshShelves = useCallback(async () => {
    const [lib, cas, jobs, g, ident] = await Promise.all([
      api.shelf("library"), api.shelf("casual"), api.jobs(), api.graph(), api.identity(),
    ]);
    setLibrary(lib.items); setCasual(cas.items); setInbox(jobs.items);
    setGraph(g); setIdentity(ident);
    return { lib: lib.items, jobs: jobs.items };
  }, []);

  useEffect(() => {
    let cancel = false;
    (async () => {
      try {
        const { lib, jobs } = await refreshShelves();
        if (cancel) return;
        if (!selectedId) {
          const first = jobs[0]?.id || lib[0]?.id;
          if (first) setSelectedId(first);
        }
      } catch (e: any) {
        if (!cancel) setError(e.message);
      }
    })();
    return () => { cancel = true; };
  }, [refreshShelves]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (!selectedId) { setCard(null); setJob(null); return; }
    let cancel = false;
    (async () => {
      try {
        if (selectedId.startsWith("job-")) {
          const j = await api.job(selectedId);
          if (cancel) return;
          setJob(j);
          setCard(j.card);
        } else {
          const c = await api.card(selectedId);
          if (cancel) return;
          setJob(null);
          setCard(c);
        }
      } catch (e: any) {
        if (!cancel) { setError(e.message); setCard(null); }
      }
    })();
    return () => { cancel = true; };
  }, [selectedId]);

  // Poll an in-flight ingest job
  useEffect(() => {
    if (!job || !["queued", "running"].includes(job.status)) return;
    const t = setInterval(async () => {
      try {
        const j = await api.job(job.id);
        setJob(j);
        if (j.card) setCard(j.card);
        if (!["queued", "running"].includes(j.status)) {
          await refreshShelves();
          await onRefreshHealth();
        }
      } catch { /* keep polling until the agent comes back */ }
    }, 250);
    return () => clearInterval(t);
  }, [job, onRefreshHealth, refreshShelves]);

  async function ingestFiles(files: File[]) {
    const f = files.find((x) => x.name.toLowerCase().endsWith(".pdf") || x.type === "application/pdf") || files[0];
    if (!f) return;
    setError(null); setMessage(null);
    try {
      const { job_id } = await api.ingestFile(f);
      setSelectedId(job_id);
      setJob({ id: job_id, status: "queued", filename: f.name, error: null, duplicate_of: null, stages: [], meta: null, card: null, timings: {} });
    } catch (e: any) {
      setError(e.message);
    }
  }
  async function ingestPath(path: string) {
    setError(null); setMessage(null);
    try {
      const { job_id } = await api.ingestPath(path);
      setSelectedId(job_id);
      setJob({ id: job_id, status: "queued", filename: path, error: null, duplicate_of: null, stages: [], meta: null, card: null, timings: {} });
    } catch (e: any) {
      setError(e.message);
    }
  }

  async function file(shelf: Shelf) {
    if (!card || card.kind !== "job") return;
    setError(null);
    try {
      const res = await api.decide(card.id, shelf);
      setMessage(res.message);
      await refreshShelves();
      await onRefreshHealth();
      setSelectedId(res.src_id);
    } catch (e: any) {
      setError(e.message);
    }
  }
  async function undo() {
    if (!card) return;
    try {
      const res = await api.undo(card.id);
      setMessage(res.message);
      await refreshShelves();
      await onRefreshHealth();
      const j = await api.job(card.id);
      setJob(j); setCard(j.card); setSelectedId(card.id);
    } catch (e: any) {
      setError(e.message);
    }
  }
  async function promote() {
    if (!card) return;
    try {
      const res = await api.promote(card.id);
      setMessage(res.message);
      await refreshShelves();
      await onRefreshHealth();
      setCard(await api.card(card.id));
    } catch (e: any) {
      setError(e.message);
    }
  }

  // Page-level drag-and-drop so a PDF dropped anywhere in the studio still ingests.
  useEffect(() => {
    function hasFiles(e: DragEvent) { return [...(e.dataTransfer?.types || [])].includes("Files"); }
    const enter = (e: DragEvent) => { if (hasFiles(e)) { e.preventDefault(); setDragging(true); } };
    const over = (e: DragEvent) => { if (hasFiles(e)) e.preventDefault(); };
    const leave = (e: DragEvent) => { if (e.target === document.documentElement || e.relatedTarget === null) setDragging(false); };
    const drop = (e: DragEvent) => {
      if (!hasFiles(e)) return;
      e.preventDefault(); setDragging(false);
      const files = e.dataTransfer?.files ? [...e.dataTransfer.files] : [];
      if (files.length) void ingestFiles(files);
    };
    window.addEventListener("dragenter", enter);
    window.addEventListener("dragover", over);
    window.addEventListener("dragleave", leave);
    window.addEventListener("drop", drop);
    return () => {
      window.removeEventListener("dragenter", enter);
      window.removeEventListener("dragover", over);
      window.removeEventListener("dragleave", leave);
      window.removeEventListener("drop", drop);
    };
  }, []); // ingestFiles is stable enough for a first pass

  return (
    <>
      <header className="chrome">
        <div className="brand">
          <span className="mark">PRD</span>
          Personal Research Dossier
          <span className="pack-title" title={pack.path || ""}>{pack.title}</span>
        </div>
        <nav>
          <span className="tag">{health.model.reachable && health.model.model_present ? "Ollama" : "Offline"}</span>
          <button type="button" className="ghost" onClick={() => api.reveal().then((r) => setMessage(r.message)).catch((e: ApiError) => setError(e.message))}>
            Reveal pack
          </button>
          <button type="button" className="ghost" onClick={onOpenSettings}>Settings</button>
        </nav>
      </header>
      <div className="workspace">
        <div className="left">
          <LiteratureList
            library={library} casual={casual} inbox={inbox}
            selectedId={selectedId} onSelect={setSelectedId}
            onDropFiles={ingestFiles} onIngestPath={ingestPath}
          />
          <div className="panel" data-testid="network-panel">
            <div className="panel-h">Citation network <span className="count">{graph ? `${graph.counts.nodes} papers · ${graph.counts.edges} links` : ""}</span></div>
            <GraphView graph={graph} selectedId={selectedId?.startsWith("job-") ? card?.src_id || null : selectedId} onSelect={setSelectedId} />
          </div>
        </div>
        <div className="right">
          <PaperPanel
            card={card} job={job} message={message} error={error}
            onFile={file} onUndo={undo} onPromote={promote}
            onRetry={() => selectedId?.startsWith("job-") && api.retry(selectedId).then(setJob)}
            onManual={(t, a) => selectedId && api.manual(selectedId, t, a).then(setJob)}
            onCancel={() => { if (selectedId?.startsWith("job-")) api.cancel(selectedId); setJob(null); setCard(null); setSelectedId(library[0]?.id || null); }}
            onOpenSource={(opts) => {
              if (!card) return;
              if (!card.has_pdf && (opts.page || opts.figureId)) {
                setError("No source PDF is stored for this record, so the page cannot be opened.");
                return;
              }
              setViewer({ page: opts.page, figureId: opts.figureId, title: opts.locator || undefined });
            }}
            onSelectRelated={setSelectedId}
          />
        </div>
      </div>
      <IdentityBar identity={identity} />
      {dragging && <div className="drop-overlay">Drop a PDF to ingest it into the local pack</div>}
      {viewer && card && (
        <PageViewer cardId={card.id} page={viewer.page} figureId={viewer.figureId} title={viewer.title} onClose={() => setViewer(null)} />
      )}
    </>
  );
}
