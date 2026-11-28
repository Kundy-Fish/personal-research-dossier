import type { Card, GraphNode } from "./api";

const FILL: Record<string, string> = {
  paper: "#5d6a7e",
  point: "#7eb8b4",
  sentence: "#9ab0d9",
  figure: "#d4b07a",
  page: "#6fbfa3",
  source: "#a89bc8",
  record: "#a89bc8",
};

function shortLabel(n: GraphNode): string {
  const raw = (n.label || n.title || n.id).trim();
  if (n.kind === "sentence") {
    // "Source sentence" repeated across a row is unreadable; prefer a page or omit.
    if (n.page) return `p. ${n.page}`;
    return "";
  }
  if (n.kind === "source" || n.kind === "paper") {
    return raw.length > 18 ? raw.slice(0, 16) + "…" : raw;
  }
  if (n.kind === "record") return "Pack record";
  return raw.length > 22 ? raw.slice(0, 20) + "…" : raw;
}

/** Hide a label when it would sit on top of a neighbour in the same band. */
export function labelVisible(n: GraphNode, all: GraphNode[]): boolean {
  const text = shortLabel(n);
  if (!text) return false;
  if (n.kind === "point" || n.kind === "paper" || n.kind === "figure" || n.kind === "record") return true;
  const close = all.filter((o) => o.id !== n.id && Math.abs(o.y - n.y) < 0.12 && Math.abs(o.x - n.x) < 0.12);
  if (close.length === 0) return true;
  // Prefer pages and figures over long source titles when packed together.
  const rank = (k?: string) => ({ page: 3, figure: 3, record: 2, point: 2, source: 1, sentence: 0 }[k || ""] ?? 0);
  return close.every((o) => rank(n.kind) >= rank(o.kind) && (n.x < o.x || (n.x === o.x && n.id < o.id)));
}

export function ProvenanceGraph({ card, onOpen }: {
  card: Card;
  onOpen: (opts: { page?: number; figureId?: string; srcId?: string; locator?: string | null }) => void;
}) {
  const g = card.provenance_graph;
  if (!g || !g.nodes.length) return null;
  const W = 800, H = 320, pad = 40;
  const pos = (n: GraphNode) => ({
    x: pad + n.x * (W - pad * 2),
    y: pad + n.y * (H - pad * 2),
  });
  const byId = Object.fromEntries(g.nodes.map((n) => [n.id, n]));
  function click(n: GraphNode) {
    if (n.kind === "figure" && n.figure_id && !n.thin) onOpen({ page: n.page || undefined, figureId: n.figure_id, locator: n.locator });
    else if (n.kind === "figure") onOpen({ page: n.page || undefined, locator: n.locator });
    else if (n.kind === "page" || n.kind === "sentence") onOpen({ page: n.page || undefined, locator: n.locator });
    else if (n.kind === "source" && n.src_id) onOpen({ srcId: n.src_id });
    else if (n.locator) onOpen({ page: n.page || undefined, locator: n.locator });
  }
  return (
    <section className="prov-graph" data-testid="provenance-graph">
      <h3>Provenance</h3>
      <svg className="prov-svg" viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Traceability graph from summary points to evidence">
        {g.edges.map((e, i) => {
          const a = byId[e.from], b = byId[e.to];
          if (!a || !b) return null;
          const pa = pos(a), pb = pos(b);
          const midY = (pa.y + pb.y) / 2;
          return (
            <path key={i} className="edge"
              d={`M ${pa.x} ${pa.y} C ${pa.x} ${midY}, ${pb.x} ${midY}, ${pb.x} ${pb.y}`} />
          );
        })}
        {g.nodes.map((n) => {
          const p = pos(n);
          const fill = FILL[n.kind || ""] || "#8e9aaf";
          const label = shortLabel(n);
          const show = labelVisible(n, g.nodes);
          const tip = n.label || n.title || n.text || n.id;
          return (
            <g key={n.id} className="n" onClick={() => click(n)} data-kind={n.kind} data-id={n.id}>
              <title>{tip}</title>
              {n.kind === "point" || n.kind === "paper" || n.kind === "record" ? (
                <rect x={p.x - 52} y={p.y - 14} width={104} height={28} rx={8} fill="#101826" stroke={fill} />
              ) : (
                <circle cx={p.x} cy={p.y} r={9} fill={fill} stroke="#0a1018" strokeWidth={1.5} />
              )}
              {show ? (
                <text x={p.x} y={n.kind === "point" || n.kind === "paper" || n.kind === "record" ? p.y + 4 : p.y + 22}
                  textAnchor="middle">{label}</text>
              ) : null}
            </g>
          );
        })}
      </svg>
      <div className="prov-legend">
        <span className="k-point">Summary point</span>
        <span className="k-sentence">Source sentence</span>
        <span className="k-figure">Figure</span>
        <span className="k-page">Page</span>
        <span className="k-source">Pack source</span>
        <span className="k-record">Pack record</span>
      </div>
    </section>
  );
}
