import type { Quote } from "./api";

export function Quotes({ quotes, note, onOpen }: { quotes: Quote[]; note: string; onOpen?: (page: number | null, locator: string | null) => void }) {
  return (
    <section className="quotes" data-testid="golden-quotes">
      <h3>Golden quotes</h3>
      {quotes.length === 0 && <p className="muted small">No standout sentences were extracted for this paper.</p>}
      {quotes.map((q, i) => (
        <blockquote className="quote" key={i}>
          {q.text}
          <footer>
            {q.locator ? (
              <button className="link" type="button" onClick={() => onOpen?.(q.page, q.locator)}>
                {q.locator}
              </button>
            ) : (
              <span className="faint">Filed summary</span>
            )}
          </footer>
        </blockquote>
      ))}
      <p className="push-note" data-testid="push-note">{note}</p>
    </section>
  );
}
