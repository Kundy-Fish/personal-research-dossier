import { useEffect, useRef, useState } from "react";
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import type { CitationGraph as Graph, GraphNode } from "./api";
import { idleBob, idleYaw } from "./graphIdle";
import { PICK_RADIUS, graphFingerprint, isWebGLAvailable, pointerNdc } from "./graphSupport";

const SHELF_COLOR: Record<string, number> = {
  library: 0x6fbfa3,
  casual: 0xa89bc8,
};
const DEFAULT_COLOR = 0x9ab0d9;
const SELECT_COLOR = 0xd4b07a;
const HOVER_COLOR = 0xc5dce0;

export function CitationGraph({ graph, selectedId, onSelect }: {
  graph: Graph | null;
  selectedId: string | null;
  onSelect: (id: string) => void;
}) {
  const wrapRef = useRef<HTMLDivElement>(null);
  const onSelectRef = useRef(onSelect);
  onSelectRef.current = onSelect;
  const selectedRef = useRef(selectedId);
  selectedRef.current = selectedId;
  const hoverRef = useRef<string | null>(null);
  const [fallback, setFallback] = useState(() => !isWebGLAvailable());
  const [hoveredId, setHoveredId] = useState<string | null>(null);
  const fingerprint = graphFingerprint(graph);

  useEffect(() => {
    if (fallback) return;
    const el = wrapRef.current;
    if (!el) return;
    if (!isWebGLAvailable()) {
      setFallback(true);
      return;
    }
    setFallback(false);

    const scene = new THREE.Scene();
    scene.fog = new THREE.FogExp2(0x07090f, 0.06);
    const camera = new THREE.PerspectiveCamera(42, 1, 0.1, 80);
    camera.position.set(0.4, 1.15, 5.2);

    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setClearColor(0x07090f, 0);
    el.appendChild(renderer.domElement);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.08;
    controls.minDistance = 2.2;
    controls.maxDistance = 14;
    controls.autoRotate = false; // we drive yaw ourselves so it never freezes

    const root = new THREE.Group();
    scene.add(root);
    scene.add(new THREE.AmbientLight(0xb8c4d8, 0.7));
    const key = new THREE.DirectionalLight(0xd8ecec, 0.9);
    key.position.set(3, 4, 5);
    scene.add(key);
    const rim = new THREE.DirectionalLight(0x7eb8b4, 0.35);
    rim.position.set(-4, -1, -3);
    scene.add(rim);

    const nodes = graph?.nodes ?? [];
    const edges = graph?.edges ?? [];
    const meshes = new Map<string, THREE.Mesh>();
    const pickMeshes: THREE.Mesh[] = [];
    const base = new Map<string, THREE.Vector3>();

    function colorFor(n: GraphNode, selected: boolean, hovered: boolean): number {
      if (selected) return SELECT_COLOR;
      if (hovered) return HOVER_COLOR;
      return SHELF_COLOR[n.shelf || ""] ?? DEFAULT_COLOR;
    }

    const matFor = (n: GraphNode, selected: boolean, hovered: boolean) => new THREE.MeshStandardMaterial({
      color: colorFor(n, selected, hovered),
      emissive: selected ? 0x5a3e18 : hovered ? 0x1c3336 : 0x102018,
      emissiveIntensity: selected ? 0.45 : hovered ? 0.32 : 0.15,
      roughness: 0.35,
      metalness: 0.18,
    });

    const visibleGeo = new THREE.SphereGeometry(0.13, 28, 20);
    const pickGeo = new THREE.SphereGeometry(PICK_RADIUS, 16, 12);
    const pickMat = new THREE.MeshBasicMaterial({ visible: false, transparent: true, opacity: 0 });

    nodes.forEach((n) => {
      const selected = n.id === selectedRef.current;
      const mesh = new THREE.Mesh(visibleGeo, matFor(n, selected, false));
      mesh.position.set(n.x, n.y, n.z ?? 0);
      mesh.userData.id = n.id;
      mesh.userData.shelf = n.shelf;
      mesh.userData.kind = "visible";
      root.add(mesh);
      meshes.set(n.id, mesh);
      base.set(n.id, mesh.position.clone());

      const pick = new THREE.Mesh(pickGeo, pickMat);
      pick.position.copy(mesh.position);
      pick.userData.id = n.id;
      pick.userData.kind = "pick";
      root.add(pick);
      pickMeshes.push(pick);
    });

    const lineMat = new THREE.LineBasicMaterial({ color: 0x4a6280, transparent: true, opacity: 0.7 });
    for (const e of edges) {
      const a = base.get(e.from), b = base.get(e.to);
      if (!a || !b) continue;
      const geo = new THREE.BufferGeometry().setFromPoints([a, b]);
      const line = new THREE.Line(geo, lineMat);
      line.userData.edge = [e.from, e.to];
      root.add(line);
    }

    const ray = new THREE.Raycaster();
    const pointer = new THREE.Vector2();
    let downX = 0, downY = 0, dragged = false;

    function hitId(ev: PointerEvent | MouseEvent): string | null {
      const rect = renderer.domElement.getBoundingClientRect();
      const ndc = pointerNdc(ev.clientX, ev.clientY, rect);
      pointer.x = ndc.x;
      pointer.y = ndc.y;
      ray.setFromCamera(pointer, camera);
      const hits = ray.intersectObjects(pickMeshes, false);
      return hits[0]?.object.userData.id ?? null;
    }

    function onPointerDown(ev: PointerEvent) {
      downX = ev.clientX;
      downY = ev.clientY;
      dragged = false;
    }
    function onPointerMove(ev: PointerEvent) {
      if (Math.hypot(ev.clientX - downX, ev.clientY - downY) > 5) dragged = true;
      const id = hitId(ev);
      if (hoverRef.current !== id) {
        hoverRef.current = id;
        setHoveredId(id);
      }
      renderer.domElement.style.cursor = id ? "pointer" : "grab";
    }
    function onPointerLeave() {
      hoverRef.current = null;
      setHoveredId(null);
      renderer.domElement.style.cursor = "grab";
    }
    function onClick(ev: MouseEvent) {
      if (dragged) return;
      const id = hitId(ev);
      if (id) onSelectRef.current(id);
    }
    renderer.domElement.addEventListener("pointerdown", onPointerDown);
    renderer.domElement.addEventListener("pointermove", onPointerMove);
    renderer.domElement.addEventListener("pointerleave", onPointerLeave);
    renderer.domElement.addEventListener("click", onClick);
    renderer.domElement.style.cursor = "grab";

    const clock = new THREE.Clock();
    clock.start();
    let raf = 0;
    const applySize = () => {
      const w = el.clientWidth || 1, h = el.clientHeight || 1;
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      // Update the canvas style as well so hit-testing matches the visible area.
      renderer.setSize(w, h, true);
    };
    const ro = new ResizeObserver(applySize);
    ro.observe(el);
    applySize();

    const tick = () => {
      raf = requestAnimationFrame(tick);
      const elapsedMs = clock.getElapsedTime() * 1000;
      // Continuous idle motion — runs every frame, including when the pointer is elsewhere.
      root.rotation.y = idleYaw(elapsedMs);
      let i = 0;
      meshes.forEach((mesh, id) => {
        const b = base.get(id)!;
        const bob = idleBob(elapsedMs, i);
        mesh.position.y = b.y + bob;
        const pick = pickMeshes[i];
        if (pick) pick.position.y = mesh.position.y;
        const selected = id === selectedRef.current;
        const hovered = id === hoverRef.current && !selected;
        const mat = mesh.material as THREE.MeshStandardMaterial;
        const want = colorFor({ id, x: 0, y: 0, shelf: mesh.userData.shelf } as GraphNode, selected, hovered);
        if (mat.userData.applied !== `${selected}-${hovered}`) {
          mat.color.setHex(want);
          mat.emissive.setHex(selected ? 0x5a3e18 : hovered ? 0x1c3336 : 0x102018);
          mat.emissiveIntensity = selected ? 0.45 : hovered ? 0.32 : 0.15;
          mat.userData.applied = `${selected}-${hovered}`;
        }
        mesh.scale.setScalar(selected || hovered ? 1.14 : 1);
        i += 1;
      });
      controls.update();
      renderer.render(scene, camera);
    };
    tick();

    return () => {
      cancelAnimationFrame(raf);
      ro.disconnect();
      renderer.domElement.removeEventListener("pointerdown", onPointerDown);
      renderer.domElement.removeEventListener("pointermove", onPointerMove);
      renderer.domElement.removeEventListener("pointerleave", onPointerLeave);
      renderer.domElement.removeEventListener("click", onClick);
      controls.dispose();
      visibleGeo.dispose();
      pickGeo.dispose();
      pickMat.dispose();
      renderer.dispose();
      scene.traverse((obj) => {
        if (obj instanceof THREE.Mesh || obj instanceof THREE.Line) {
          if (obj.geometry !== visibleGeo && obj.geometry !== pickGeo) obj.geometry.dispose();
          const m = obj.material;
          if (Array.isArray(m)) m.forEach((x) => x.dispose());
          else if (m !== pickMat) m.dispose();
        }
      });
      if (renderer.domElement.parentNode === el) el.removeChild(renderer.domElement);
    };
    // Fingerprint (not selectedId) so highlighting can update in place.
  }, [fingerprint, fallback]); // eslint-disable-line react-hooks/exhaustive-deps

  if (fallback) {
    return (
      <div className="graph-wrap graph-fallback" data-testid="citation-graph" data-fallback="webgl">
        <p className="graph-fallback-note">
          3D view needs WebGL in this browser. Here is a static list of the same papers — click one to open it.
        </p>
        <ul className="graph-fallback-list">
          {(graph?.nodes ?? []).map((n) => (
            <li key={n.id}>
              <button
                type="button"
                className={"graph-fallback-item" + (n.id === selectedId ? " selected" : "") + (n.id === hoveredId ? " hovered" : "")}
                onClick={() => onSelect(n.id)}
                onMouseEnter={() => setHoveredId(n.id)}
                onMouseLeave={() => setHoveredId(null)}
              >
                {n.label || n.title || n.id}
              </button>
            </li>
          ))}
        </ul>
        <div className="graph-hint">Click a paper to open it</div>
      </div>
    );
  }

  return (
    <div className="graph-wrap" data-testid="citation-graph">
      <div ref={wrapRef} style={{ width: "100%", height: "100%" }} />
      <div className="graph-hint">Drag to orbit · scroll to zoom · hover and click a node to open it</div>
    </div>
  );
}
