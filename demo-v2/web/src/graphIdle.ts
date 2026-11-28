/** Clock-based idle motion for the 3D citation network (unit-tested, used every rAF tick). */

export const IDLE_YAW_RATE = 0.12; // radians per second
export const IDLE_BOB_AMP = 0.045;
export const IDLE_BOB_FREQ = 0.7;

/** Continuous yaw in radians from elapsed milliseconds. Independent of pointer input. */
export function idleYaw(elapsedMs: number, rate = IDLE_YAW_RATE): number {
  return (elapsedMs / 1000) * rate;
}

/** Gentle vertical drift for node i, in world units. */
export function idleBob(elapsedMs: number, index: number, amp = IDLE_BOB_AMP): number {
  return Math.sin((elapsedMs / 1000) * IDLE_BOB_FREQ + index * 0.9) * amp;
}
