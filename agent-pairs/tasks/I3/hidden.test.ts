import { describe, expect, it } from "vitest";

import { pointCenter, pointFrom, pointScaleFromOrigin } from "./math/src/point";

import type { GlobalPoint } from "./math/src/types";

const p = (x: number, y: number) => pointFrom<GlobalPoint>(x, y);
const center = pointCenter as unknown as (...points: GlobalPoint[]) => GlobalPoint;
const scale = pointScaleFromOrigin as unknown as (pt: GlobalPoint, mid: GlobalPoint, m: number | [number, number]) => GlobalPoint;

describe("x1 hidden I3", () => {
  it("averages any number of points", () => {
    expect(center(p(0, 0), p(4, 2))).toEqual([2, 1]);
    expect(center(p(0, 0), p(3, 0), p(0, 6))).toEqual([1, 2]);
    expect(center(p(5, -5))).toEqual([5, -5]);
    expect(center(p(1, 1), p(2, 2), p(3, 3), p(6, 2))).toEqual([3, 2]);
    expect(() => center()).toThrow(RangeError);
  });
  it("scales offsets per axis with a pair, uniformly with a number", () => {
    expect(scale(p(3, 5), p(1, 1), [2, 0.5])).toEqual([5, 3]);
    expect(scale(p(3, 5), p(1, 1), [-1, 1])).toEqual([-1, 5]);
    expect(scale(p(3, 5), p(1, 1), 2)).toEqual([5, 9]);
  });
});
