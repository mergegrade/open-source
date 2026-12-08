import { describe, expect, it } from "vitest";

import { isPoint, isValidPoint, pointFrom, pointFromArray } from "./math/src/point";

import type { GlobalPoint } from "./math/src/types";

describe("x1 hidden I2", () => {
  it("rejects non-finite coordinates in the point check", () => {
    expect(isPoint([1, 2])).toBe(true);
    expect(isPoint([Infinity, 2])).toBe(false);
    expect(isPoint([1, -Infinity])).toBe(false);
    expect(isPoint([NaN, 1])).toBe(false);
    expect(isPoint([1, "2"])).toBe(false);
    expect(isPoint([1, 2, 3])).toBe(false);
    expect(isValidPoint([Infinity, 2])).toBe(false);
  });
  it("builds from arrays of exactly two finite numbers", () => {
    expect(pointFromArray<GlobalPoint>([3, 4])).toEqual([3, 4]);
    expect(pointFromArray<GlobalPoint>([3, Infinity])).toBeUndefined();
    expect(pointFromArray<GlobalPoint>([NaN, 4])).toBeUndefined();
    expect(pointFromArray<GlobalPoint>(["3", 4] as unknown as number[])).toBeUndefined();
    expect(pointFromArray<GlobalPoint>([1])).toBeUndefined();
  });
  it("throws for non-finite object coordinates, naming them", () => {
    expect(pointFrom<GlobalPoint>({ x: 1, y: 2 })).toEqual([1, 2]);
    expect(() => pointFrom<GlobalPoint>({ x: NaN, y: 2 })).toThrow(TypeError);
    expect(() => pointFrom<GlobalPoint>({ x: NaN, y: 2 })).toThrow(/\bx\b/);
    expect(() => pointFrom<GlobalPoint>({ x: 1, y: Infinity })).toThrow(/\by\b/);
    expect(() => pointFrom<GlobalPoint>({ x: 1, y: "2" as unknown as number })).toThrow(TypeError);
    expect(pointFrom<GlobalPoint>(NaN, Infinity)).toEqual([NaN, Infinity]);
  });
});
