import { describe, expect, it } from "vitest";

import { getStepSizedValue } from "./excalidraw/components/Stats/utils";

describe("x1 hidden N1", () => {
  it("rounds to the nearest step, halves away from zero, for both signs", () => {
    expect(getStepSizedValue(14, 10)).toBe(10);
    expect(getStepSizedValue(15, 10)).toBe(20);
    expect(getStepSizedValue(-14, 10)).toBe(-10);
    expect(getStepSizedValue(-15, 10)).toBe(-20);
    expect(getStepSizedValue(-16, 10)).toBe(-20);
    expect(Object.is(getStepSizedValue(-4, 10), 0)).toBe(true);
    expect(getStepSizedValue(37, 5)).toBe(35);
  });
  it("leaves no residue for decimal steps", () => {
    expect(getStepSizedValue(0.3, 0.1)).toBe(0.3);
    expect(getStepSizedValue(0.29, 0.1)).toBe(0.3);
    expect(getStepSizedValue(1.13, 0.25)).toBe(1.25);
    expect(getStepSizedValue(-0.74, 0.25)).toBe(-0.75);
    expect(getStepSizedValue(2.675, 0.01)).toBe(2.68);
  });
  it("rejects step sizes that are not positive and finite", () => {
    for (const step of [0, -5, NaN, Infinity]) {
      expect(() => getStepSizedValue(10, step)).toThrow(RangeError);
    }
  });
});
