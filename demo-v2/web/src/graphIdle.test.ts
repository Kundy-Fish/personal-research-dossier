import { describe, expect, it } from "vitest";
import { IDLE_BOB_AMP, idleBob, idleYaw } from "./graphIdle";

describe("idle animation (clock-based, not pointer-driven)", () => {
  it("yaw increases steadily with elapsed time", () => {
    const a = idleYaw(0);
    const b = idleYaw(1000);
    const c = idleYaw(2000);
    expect(a).toBe(0);
    expect(b).toBeGreaterThan(a);
    expect(c).toBeGreaterThan(b);
    expect(c - b).toBeCloseTo(b - a, 8);
  });

  it("bob stays within amplitude and moves while idle", () => {
    const samples = [0, 200, 500, 900, 1400].map((t) => idleBob(t, 0));
    expect(samples.some((v, i, arr) => i > 0 && v !== arr[0])).toBe(true);
    for (const v of samples) expect(Math.abs(v)).toBeLessThanOrEqual(IDLE_BOB_AMP + 1e-9);
  });
});
