import type { Card, FigureMeta, Point } from "./api";
import { api } from "./api";

const STEPS: { key: "methodology" | "explanation" | "novelty"; label: string }[] = [
  { key: "methodology", label: "Methodology" },
  { key: "explanation", label: "Explanation" },
  { key: "novelty", label: "Overall novelty" },
];

function usesPageRender(f: FigureMeta): boolean {
  return Boolean(f.thin || f.prefer_page);
}

export function Roadmap({ card, onOpen }: {
  card: Card;
  onOpen: (opts: { page?: number; figureId?: string; locator?: string | null }) => void;
}) {
  const summary = card.summary;
  if (!summary) return <p className="muted">No three-point summary yet.</p>;
  return (
    <div data-testid="summary-roadmap-wrap">
      {!card.has_pdf && (
        <div className="placeholder" data-testid="no-pdf-placeholder">
          No source PDF is stored for this record, so pages and figures cannot be opened.
        </div>
      )}
      <ol className="roadmap" data-testid="summary-roadmap">
      {STEPS.map((step, i) => {
        const pt: Point = summary[step.key];
        const figs = pt?.figures || [];
        const traces = pt?.traces || (pt?.locator ? [{ locator: pt.locator, page: 0 }] : []);
        const showPagePreview = figs.length === 0 && !!card.has_pdf && traces.some((t) => t.page);
        const previewPage = traces.find((t) => t.page)?.page;
        return (
          <li className="road-step" key={step.key} data-head={step.key}>
            <div className="rail" aria-hidden="true">
              <div className="node">{i + 1}</div>
              <div className="stem" />
            </div>
            <div className="road-body">
              <h2>{step.label}</h2>
              <p>{pt?.text || "Not stated clearly in the extracted text."}</p>
              {traces.length > 0 ? (
                <div className="traces">
                  {traces.map((t, j) => (
                    <button
                      key={j}
                      type="button"
                      className="trace"
                      onClick={() => onOpen({ page: t.page || undefined, locator: t.locator })}
                    >
                      {t.figure ? `${t.figure} · ${t.locator}` : t.locator}
                    </button>
                  ))}
                </div>
              ) : null}
              {figs.map((f) => {
                const preferPage = usesPageRender(f);
                return (
                  <figure className={"fig-expand" + (preferPage ? " page-fallback" : "")} key={f.id}>
                    <button type="button" className="link" style={{ display: "block", width: "100%", padding: 0, border: 0 }}
                      onClick={() => onOpen({
                        page: f.page,
                        figureId: preferPage ? undefined : f.id,
                        locator: `p. ${f.page}`,
                      })}>
                      <img
                        src={preferPage ? api.pageUrl(card.id, f.page) : api.figureUrl(card.id, f.id)}
                        alt={f.caption || f.label}
                      />
                    </button>
                    <figcaption>
                      {f.label}{f.caption ? ` — ${f.caption}` : ""} · {`p. ${f.page}`}
                      {preferPage ? " (full page; the extracted crop was too thin)" : ""}
                    </figcaption>
                  </figure>
                );
              })}
              {showPagePreview && previewPage ? (
                <figure className="fig-expand page-fallback">
                  <button type="button" className="link" style={{ display: "block", width: "100%", padding: 0, border: 0 }}
                    onClick={() => onOpen({ page: previewPage, locator: `p. ${previewPage}` })}>
                    <img src={api.pageUrl(card.id, previewPage)} alt={`Page ${previewPage} of the paper`} />
                  </button>
                  <figcaption>Source page {previewPage}</figcaption>
                </figure>
              ) : null}
            </div>
          </li>
        );
      })}
      </ol>
    </div>
  );
}
