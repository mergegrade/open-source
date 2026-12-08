import { describe, expect, it } from "vitest";

import { pointFrom, pointRotateDegs, pointRotateRads } from "./math/src/point";

import type { Degrees, GlobalPoint, Radians } from "./math/src/types";

const p = (x: number, y: number) => pointFrom<GlobalPoint>(x, y);
const degs = (a: number) => a as Degrees;
const rads = (a: number) => a as Radians;
const noNegativeZero = (q: readonly number[]) => q.every((v) => !Object.is(v, -0));

describe("x1 hidden I1", () => {
  it("rotates by quarter turns in degrees exactly", () => {
    expect(pointRotateDegs(p(3, 1), p(1, 1), degs(90))).toEqual([1, 3]);
    expect(pointRotateDegs(p(3, 1), p(1, 1), degs(180))).toEqual([-1, 1]);
    expect(pointRotateDegs(p(3, 1), p(1, 1), degs(270))).toEqual([1, -1]);
    expect(pointRotateDegs(p(3, 1), p(1, 1), degs(-90))).toEqual([1, -1]);
    expect(pointRotateDegs(p(3, 1), p(1, 1), degs(450))).toEqual([1, 3]);
    expect(pointRotateDegs(p(0.1, 0.2), p(0, 0), degs(360))).toEqual([0.1, 0.2]);
    const r = pointRotateDegs(p(1, 0), p(0, 0), degs(180));
    expect(r).toEqual([-1, 0]);
    expect(noNegativeZero(r)).toBe(true);
  });
  it("rotates by quarter turns in radians exactly, within 1e-9", () => {
    expect(pointRotateRads(p(3, 1), p(1, 1), rads(Math.PI / 2))).toEqual([1, 3]);
    expect(pointRotateRads(p(5, 7), p(2, 2), rads(-Math.PI))).toEqual([-1, -3]);
    expect(pointRotateRads(p(5, 7), p(2, 2), rads(3 * Math.PI / 2 + 5e-10))).toEqual([7, -1]);
    expect(noNegativeZero(pointRotateRads(p(0, 1), p(0, 0), rads(Math.PI)))).toBe(true);
  });
  it("keeps other angles and returns the same point for zero", () => {
    const q = pointRotateDegs(p(1, 0), p(0, 0), degs(45));
    expect(q[0]).toBeCloseTo(Math.SQRT1_2, 12);
    expect(q[1]).toBeCloseTo(Math.SQRT1_2, 12);
    const r = pointRotateRads(p(1, 0), p(0, 0), rads(Math.PI / 2 + 1e-6));
    expect(r[0]).not.toBe(0);
    const same = p(4, 4);
    expect(pointRotateDegs(same, p(0, 0), degs(0))).toBe(same);
    expect(pointRotateRads(same, p(0, 0), rads(0))).toBe(same);
  });
});
