import { describe, expect, it } from "vitest";

import { isPointWithinBounds, pointFrom, pointsEqual } from "./math/src/point";

import type { GlobalPoint } from "./math/src/types";

const p = (x: number, y: number) => pointFrom<GlobalPoint>(x, y);
const within = isPointWithinBounds as unknown as (a: GlobalPoint, q: GlobalPoint, b: GlobalPoint, tolerance?: number) => boolean;

describe("x1 hidden I4", () => {
  it("widens the box by a tolerance", () => {
    expect(within(p(0, 0), p(10.0000001, 5), p(10, 10))).toBe(false);
    expect(within(p(0, 0), p(10.0000001, 5), p(10, 10), 1e-6)).toBe(true);
    expect(within(p(10, 10), p(-0.5, -0.5), p(0, 0), 0.5)).toBe(true);
    expect(within(p(10, 10), p(-0.6, 5), p(0, 0), 0.5)).toBe(false);
    expect(within(p(0, 0), p(5, 5), p(10, 10))).toBe(true);
    expect(() => within(p(0, 0), p(5, 5), p(10, 10), -1)).toThrow(RangeError);
  });
  it("handles NaN and infinite coordinates in equality", () => {
    expect(pointsEqual(p(NaN, 0), p(NaN, 0))).toBe(false);
    expect(pointsEqual(p(NaN, 0), p(0, 0), Infinity)).toBe(false);
    expect(pointsEqual(p(Infinity, 1), p(Infinity, 1))).toBe(true);
    expect(pointsEqual(p(Infinity, 1), p(-Infinity, 1), Infinity)).toBe(false);
    expect(pointsEqual(p(Infinity, 1), p(1e308, 1), Infinity)).toBe(false);
    expect(pointsEqual(p(1, 1), p(1.00001, 1))).toBe(true);
    expect(pointsEqual(p(1, 1), p(1.1, 1))).toBe(false);
    expect(pointsEqual(p(1, 1), p(1.1, 1), 0.2)).toBe(true);
  });
});
