import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import type { Card } from "./api";
import { IdentityBar } from "./IdentityBar";
import { LiteratureList } from "./LiteratureList";

afterEach(cleanup);
import { ProvenanceGraph } from "./ProvenanceGraph";
import { Quotes } from "./Quotes";
import { Roadmap } from "./Roadmap";

const card: Card = {
  id: "SRC-0001", kind: "record", status: "filed", read_only: true,
  title: "Measuring Massive Multitask Language Understanding",
  authors: ["Dan Hendrycks"], year: 2021, identifiers: {}, filename: null,
  summary: {
    methodology: { text: "Builds a multiple-choice test of 57 subjects.", locator: "p. 2", traces: [{ locator: "p. 2", page: 2 }], figures: [] },
    explanation: { text: "Most models score near random.", locator: "p. 4", traces: [{ locator: "p. 4", page: 4 }], figures: [] },
    novelty: { text: "Moves evaluation from narrow linguistic tasks to broad knowledge.", locator: null, traces: [], figures: [] },
  },
  provenance: null, summary_error: null, shelf: "library", src_id: "SRC-0001",
  layers: [], premium_unlocked: true,
  quotes: [
    { text: "Most models score near random, while the largest GPT-3 model improves on random chance.", locator: "p. 4", page: 4 },
  ],
  figures: [], has_pdf: false, related: [],
  provenance_graph: {
    nodes: [
      { id: "paper:SRC-0001", kind: "paper", label: "MMLU", x: 0.5, y: 0.1 },
      { id: "point:methodology", kind: "point", head: "methodology", label: "Methodology", x: 0.2, y: 0.35 },
      { id: "point:explanation", kind: "point", head: "explanation", label: "Explanation", x: 0.5, y: 0.35 },
      { id: "page:2", kind: "page", label: "p. 2", page: 2, locator: "p. 2", x: 0.2, y: 0.85 },
    ],
    edges: [
      { from: "point:methodology", to: "paper:SRC-0001", rel: "summarises" },
      { from: "point:methodology", to: "page:2", rel: "located_on" },
    ],
  },
  push_note: "Golden quotes stay on this page by design. Daily push and email are deferred until a later mobile app.",
};

describe("right-hand paper UI", () => {
  it("renders the three points as a roadmap with clickable source traces", () => {
    render(<Roadmap card={card} onOpen={() => {}} />);
    const road = screen.getByTestId("summary-roadmap");
    expect(road.querySelectorAll(".road-step")).toHaveLength(3);
    expect(road.querySelector(".stem")).toBeTruthy(); // flow connector, not a flat list
    expect(screen.getByText("Methodology")).toBeTruthy();
    expect(screen.getByText("Explanation")).toBeTruthy();
    expect(screen.getByRole("button", { name: "p. 2" })).toBeTruthy();
  });

  it("keeps golden quotes and the push-deferred note visible without a click", () => {
    render(<Quotes quotes={card.quotes} note={card.push_note} />);
    expect(screen.getByTestId("golden-quotes").textContent).toContain("Most models score near random");
    expect(screen.getByTestId("push-note").textContent).toMatch(/deferred/i);
    expect(screen.getByTestId("push-note").textContent).toMatch(/mobile app/i);
  });

  it("renders a provenance / traceability graph with point and page nodes", () => {
    render(<ProvenanceGraph card={card} onOpen={() => {}} />);
    const g = screen.getByTestId("provenance-graph");
    expect(g.querySelector("[data-kind='point']")).toBeTruthy();
    expect(g.querySelector("[data-kind='page']")).toBeTruthy();
    expect(g.querySelector("path.edge")).toBeTruthy();
  });

  it("shows the updating identity line", () => {
    render(<IdentityBar identity={{ text: "You are an expert in LLM evaluation, focused on benchmark leakage.", expert_in: "LLM evaluation", focused_on: "benchmark leakage", library: 4, casual: 0 }} />);
    expect(screen.getByTestId("identity-line").textContent).toContain("You are an expert in LLM evaluation");
  });
});

const seedCard: Card = {
  ...card,
  has_pdf: false,
  summary: {
    methodology: { text: "Builds a multiple-choice test of 57 subjects.", locator: null, traces: [], figures: [] },
    explanation: { text: "Most models score near random.", locator: null, traces: [], figures: [] },
    novelty: { text: "Moves evaluation from narrow linguistic tasks to broad knowledge.", locator: null, traces: [], figures: [] },
  },
  provenance_graph: {
    nodes: [
      { id: "paper:SRC-0001", kind: "paper", label: "MMLU", x: 0.5, y: 0.1 },
      { id: "point:methodology", kind: "point", head: "methodology", label: "Methodology", x: 0.2, y: 0.35 },
      { id: "record:SRC-0001", kind: "record", label: "SRC-0001", x: 0.2, y: 0.7 },
    ],
    edges: [
      { from: "point:methodology", to: "paper:SRC-0001", rel: "summarises" },
      { from: "point:methodology", to: "record:SRC-0001", rel: "stored_as" },
    ],
  },
};

describe("round-2 review fixes", () => {
  it("shows an honest no-PDF placeholder on seed records without locators, and no stray 0", () => {
    render(<Roadmap card={seedCard} onOpen={() => {}} />);
    expect(screen.getByTestId("no-pdf-placeholder").textContent).toMatch(/no source PDF is stored/i);
    const road = screen.getByTestId("summary-roadmap");
    for (const step of road.querySelectorAll(".road-step")) {
      expect(step.textContent || "").not.toMatch(/(^|\s)0(\s|$)/);
    }
  });

  it("opens the page render instead of a thin figure crop", () => {
    const opens: Array<{ page?: number; figureId?: string }> = [];
    const withThin: Card = {
      ...card,
      has_pdf: true,
      summary: {
        ...card.summary!,
        explanation: {
          text: "See the pipeline.",
          locator: "p. 4",
          traces: [{ locator: "p. 4", page: 4 }],
          figures: [{
            id: "fig-thin", kind: "figure", label: "Figure 2", caption: "Pipeline",
            page: 4, width: 1046, height: 64, url: "/api/figures/fig-thin", thin: true, prefer_page: true,
          }],
        },
      },
    };
    render(<Roadmap card={withThin} onOpen={(opts) => opens.push(opts)} />);
    const img = screen.getByAltText("Pipeline") as HTMLImageElement;
    expect(img.src).toMatch(/\/pages\/4/);
    img.closest("button")?.click();
    expect(opens[0]?.page).toBe(4);
    expect(opens[0]?.figureId).toBeUndefined();
  });

  it("tucks the leftover absolute-path field and keeps a scrollable literature list", () => {
    render(
      <LiteratureList
        library={[
          { id: "SRC-0001", title: "One", year: 2021, has_summary: true, path: "" },
          { id: "SRC-0002", title: "Two", year: 2022, has_summary: true, path: "" },
          { id: "SRC-0003", title: "Three", year: 2023, has_summary: true, path: "" },
          { id: "SRC-0004", title: "Four", year: 2023, has_summary: true, path: "" },
        ]}
        casual={[]} inbox={[]} selectedId="SRC-0001" onSelect={() => {}}
        onDropFiles={() => {}} onIngestPath={() => {}}
      />,
    );
    const details = screen.getByTestId("path-ingest");
    expect(details.tagName).toBe("DETAILS");
    expect((details as HTMLDetailsElement).open).toBe(false);
    expect(screen.queryByPlaceholderText("/absolute/path/paper.pdf")).toBeTruthy();
    const scroll = screen.getByTestId("literature-scroll");
    expect(scroll.querySelectorAll(".lit-item")).toHaveLength(4);
  });

  it("renders pack-record provenance without a soup of Source sentence labels", () => {
    render(<ProvenanceGraph card={seedCard} onOpen={() => {}} />);
    const g = screen.getByTestId("provenance-graph");
    expect(g.querySelector("[data-kind='record']")).toBeTruthy();
    const labels = [...g.querySelectorAll("text")].map((t) => t.textContent);
    expect(labels.filter((t) => t === "Source sentence")).toHaveLength(0);
    expect(labels).toContain("Pack record");
  });

  it("gives the identity line a roomier bar", () => {
    render(<IdentityBar identity={{ text: "You are an expert in LLM evaluation, focused on benchmark leakage.", expert_in: "LLM evaluation", focused_on: "benchmark leakage", library: 4, casual: 0 }} />);
    expect(screen.getByTestId("identity-line").className).toBe("identity");
  });
});
