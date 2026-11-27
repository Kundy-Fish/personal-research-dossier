// Thin client for the local agent. The browser stores nothing durable:
// every read/write goes to the agent, which owns the pack on disk.
export type Point = { text: string; locator: string | null };
export type Summary = { methodology: Point; explanation: Point; novelty: Point };
export type LayerMeta = { n: number; key: string; title: string; premium: boolean; slots: string[] };
export type Card = {
  id: string; kind: "job" | "record"; status: string; read_only: boolean; title: string;
  authors: string[]; year: number | null; identifiers: Record<string, string | null>;
  filename: string | null; summary: Summary | null; provenance: Record<string, string> | null;
  summary_error: { code: string; message: string } | null; shelf: string | null; src_id: string | null;
  path?: string; annotation?: string; tags?: string[]; layers: LayerMeta[]; premium_unlocked: boolean;
};
export type Stage = { key: string; label: string; state: "done" | "active" | "failed" | "pending" };
export type JobView = {
  id: string; status: string; filename: string; error: { code: string; message: string } | null;
  duplicate_of: string | null; stages: Stage[]; meta: { title: string; authors: string[]; year: number | null } | null;
  card: Card | null; timings: Record<string, number>;
};
export type UnfiledJob = { id: string; status: string; filename: string; title: string; year: number | null; created: number };
export type PackInfo = {
  open: boolean; path: string | null; title?: string; pack_id?: string; error?: string | null;
  counts?: { library: number; casual: number }; warnings?: string[];
};
export type Health = {
  ok: boolean; version: string; model: { provider: string; reachable: boolean; model_present: boolean; message: string };
  pack: PackInfo; premium_unlocked: boolean; egress: string; config_path: string; cache_dir: string;
};

export class ApiError extends Error {
  code: string;
  constructor(code: string, message: string) { super(message); this.code = code; }
}

async function req<T>(method: string, url: string, body?: unknown): Promise<T> {
  let res: Response;
  try {
    res = await fetch(url, {
      method,
      headers: body instanceof FormData || body === undefined ? undefined : { "Content-Type": "application/json" },
      body: body instanceof FormData ? body : body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError("agent_unreachable", "The local agent is not reachable. Is `prd-demo serve` running?");
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const d = (data && data.detail) || {};
    throw new ApiError(d.code || String(res.status), d.message || (typeof d === "string" ? d : `HTTP ${res.status}`));
  }
  return data as T;
}

export const api = {
  health: () => req<Health>("GET", "/api/health"),
  openPack: (path: string, mode: "open" | "create" | "seed") => req<PackInfo>("POST", "/api/pack/open", { path, mode }),
  reloadPack: () => req<PackInfo>("POST", "/api/pack/reload"),
  reveal: () => req<{ ok: boolean; message: string }>("POST", "/api/pack/reveal"),
  ingestFile: (f: File) => { const fd = new FormData(); fd.append("file", f); return req<{ job_id: string }>("POST", "/api/ingest", fd); },
  ingestPath: (path: string) => req<{ job_id: string }>("POST", "/api/ingest", { path }),
  job: (id: string) => req<JobView>("GET", `/api/jobs/${id}`),
  jobs: () => req<{ items: UnfiledJob[] }>("GET", "/api/jobs"),
  retry: (id: string) => req<JobView>("POST", `/api/jobs/${id}/retry`),
  manual: (id: string, title: string, abstract: string) => req<JobView>("POST", `/api/jobs/${id}/manual`, { title, abstract }),
  cancel: (id: string) => req("DELETE", `/api/jobs/${id}`),
  card: (id: string) => req<Card>("GET", `/api/cards/${id}`),
  layer: (id: string, n: number) => req<any>("GET", `/api/cards/${id}/layers/${n}`),
  decide: (id: string, shelf: "library" | "casual") =>
    req<{ ok: boolean; src_id: string; path: string; message: string }>("POST", `/api/cards/${id}/decision`, { shelf }),
  undo: (id: string) => req<{ ok: boolean; message: string }>("POST", `/api/cards/${id}/undo`),
  shelf: (name: string) => req<{ shelf: string; items: { id: string; title: string; year: number | null; has_summary: boolean; path: string }[] }>("GET", `/api/shelves/${name}`),
  record: (id: string) => req<Card>("GET", `/api/records/${id}`),
  promote: (id: string) => req<{ ok: boolean; message: string }>("POST", `/api/records/${id}/promote`),
  digestPreview: () => req<any>("GET", "/api/digest/preview"),
  digestSend: () => req<any>("POST", "/api/digest/send"),
  settings: () => req<any>("GET", "/api/settings"),
  saveSettings: (s: any) => req<any>("PUT", "/api/settings", s),
};
