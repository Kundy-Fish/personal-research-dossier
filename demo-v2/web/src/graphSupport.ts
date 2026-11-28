import type { CitationGraph as Graph } from "./api";

/** Stable key so a new object identity from the parent does not remount the scene. */
export function graphFingerprint(graph: Graph | null): string {
  if (!graph) return "";
  const nodes = [...graph.nodes]
    .map((n) => `${n.id}:${n.x.toFixed(3)}:${n.y.toFixed(3)}:${(n.z ?? 0).toFixed(3)}:${n.shelf ?? ""}`)
    .sort()
    .join("|");
  const edges = [...graph.edges].map((e) => `${e.from}->${e.to}:${e.rel}`).sort().join("|");
  return `${nodes}#${edges}`;
}

/** Invisible pick-sphere radius (world units). Visible spheres are 0.13. */
export const PICK_RADIUS = 0.32;

export function isWebGLAvailable(): boolean {
  try {
    const canvas = document.createElement("canvas");
    return !!(
      canvas.getContext("webgl")
      || canvas.getContext("webgl2")
      || canvas.getContext("experimental-webgl")
    );
  } catch {
    return false;
  }
}

/** NDC from a pointer event and an element bounding rect. */
export function pointerNdc(clientX: number, clientY: number, rect: { left: number; top: number; width: number; height: number }): { x: number; y: number } {
  const w = rect.width || 1, h = rect.height || 1;
  return {
    x: ((clientX - rect.left) / w) * 2 - 1,
    y: -((clientY - rect.top) / h) * 2 + 1,
  };
}
