import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

afterEach(cleanup);
import { CitationGraph } from "./CitationGraph";
import { graphFingerprint, isWebGLAvailable, PICK_RADIUS, pointerNdc } from "./graphSupport";
import type { CitationGraph as Graph } from "./api";

const graph: Graph = {
  nodes: [
    { id: "SRC-0001", label: "MMLU", x: 0, y: 0, z: 0, shelf: "library" },
    { id: "SRC-0002", label: "HELM", x: 1, y: 0, z: 0, shelf: "library" },
  ],
  edges: [{ from: "SRC-0001", to: "SRC-0002", rel: "cites" }],
  counts: { nodes: 2, edges: 1, library: 2, casual: 0 },
};

describe("citation graph helpers", () => {
  it("fingerprints graph data, not object identity", () => {
    const a = graphFingerprint(graph);
    const b = graphFingerprint({ ...graph, nodes: [...graph.nodes], edges: [...graph.edges] });
    expect(a).toBe(b);
    const c = graphFingerprint({
      ...graph,
      nodes: [...graph.nodes, { id: "SRC-0003", label: "New", x: 0, y: 1, z: 0, shelf: "library" }],
      counts: { ...graph.counts, nodes: 3, library: 3 },
    });
    expect(c).not.toBe(a);
  });

  it("maps pointer events into NDC for hit-testing", () => {
    const ndc = pointerNdc(150, 50, { left: 100, top: 0, width: 100, height: 100 });
    expect(ndc.x).toBe(0);
    expect(ndc.y).toBe(0);
    expect(PICK_RADIUS).toBeGreaterThan(0.13);
  });
});

describe("citation graph fallback (no WebGL)", () => {
  it("renders a static, clickable fallback when WebGL is unavailable", () => {
    expect(isWebGLAvailable()).toBe(false);
    const onSelect = vi.fn();
    render(<CitationGraph graph={graph} selectedId="SRC-0001" onSelect={onSelect} />);
    const el = screen.getByTestId("citation-graph");
    expect(el.getAttribute("data-fallback")).toBe("webgl");
    fireEvent.click(screen.getByRole("button", { name: "HELM" }));
    expect(onSelect).toHaveBeenCalledWith("SRC-0002");
  });
});
