import type { ChangeEvent, DragEvent } from "react";
import { useRef } from "react";
import type { ShelfItem, UnfiledJob } from "./api";

export function LiteratureList({
  library, casual, inbox, selectedId, onSelect, onDropFiles, onIngestPath,
}: {
  library: ShelfItem[];
  casual: ShelfItem[];
  inbox: UnfiledJob[];
  selectedId: string | null;
  onSelect: (id: string) => void;
  onDropFiles: (files: File[]) => void;
  onIngestPath: (path: string) => void;
}) {
  const fileRef = useRef<HTMLInputElement>(null);
  const pathRef = useRef<HTMLInputElement>(null);

  function filesFrom(e: DragEvent | ChangeEvent<HTMLInputElement>): File[] {
    if ("dataTransfer" in e && e.dataTransfer?.files) return [...e.dataTransfer.files];
    const input = e.target as HTMLInputElement;
    return input.files ? [...input.files] : [];
  }

  return (
    <div className="panel" data-testid="literature-list">
      <div className="panel-h">
        Literature
        <span className="count">{library.length} in library</span>
      </div>
      <div
        className="dropzone"
        tabIndex={0}
        data-testid="dropzone"
        onClick={() => fileRef.current?.click()}
        onDragOver={(e) => { e.preventDefault(); e.currentTarget.classList.add("over"); }}
        onDragLeave={(e) => e.currentTarget.classList.remove("over")}
        onDrop={(e) => { e.preventDefault(); e.currentTarget.classList.remove("over"); onDropFiles(filesFrom(e)); }}
      >
        Drop a PDF here, or click to choose one
        <div className="faint small" style={{ marginTop: 4 }}>Stored only in the local pack folder</div>
      </div>
      <input ref={fileRef} type="file" accept="application/pdf,.pdf" hidden
        onChange={(e) => { onDropFiles(filesFrom(e)); e.currentTarget.value = ""; }} />
      <details className="path-ingest" data-testid="path-ingest">
        <summary>Open from a local path</summary>
        <form
          className="small path-ingest-form"
          onSubmit={(e) => { e.preventDefault(); const v = pathRef.current?.value.trim(); if (v) onIngestPath(v); }}
        >
          <input ref={pathRef} placeholder="/absolute/path/paper.pdf" aria-label="Absolute path to a local PDF" />
          <button type="submit">Open</button>
        </form>
      </details>
      <div className="lit-scroll" data-testid="literature-scroll">
        {inbox.map((j) => (
          <button key={j.id} type="button" className={"lit-item inbox" + (selectedId === j.id ? " active" : "")}
            onClick={() => onSelect(j.id)}>
            <span className="t"><span className="badge inbox">Inbox</span>{j.title}</span>
            <span className="m">{j.year ?? "Unfiled"} · {j.filename}</span>
          </button>
        ))}
        {library.map((r) => (
          <button key={r.id} type="button" className={"lit-item" + (selectedId === r.id ? " active" : "")}
            onClick={() => onSelect(r.id)}>
            <span className="t"><span className="badge library">Library</span>{r.title}</span>
            <span className="m">{[r.year, r.id].filter(Boolean).join(" · ")}</span>
          </button>
        ))}
        {!library.length && !inbox.length && (
          <p className="muted small" style={{ padding: "8px 10px" }}>No library papers yet. Drop a PDF to begin.</p>
        )}
        {!!casual.length && (
          <div className="casual-block">
            <div className="sub">Casual reading · {casual.length}</div>
            {casual.map((r) => (
              <button key={r.id} type="button" className={"lit-item" + (selectedId === r.id ? " active" : "")}
                onClick={() => onSelect(r.id)}>
                <span className="t"><span className="badge casual">Casual</span>{r.title}</span>
                <span className="m">{[r.year, r.id].filter(Boolean).join(" · ")}</span>
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
