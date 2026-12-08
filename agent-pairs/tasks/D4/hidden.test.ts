import { describe, expect, it } from "vitest";
import { pointRates, type PointRow } from "../src/metrics/point-rates";
import { weekFrom } from "../src/metrics/weekly";

const WEEK = weekFrom("2026-12-07"); // current window 2026-11-16 .. 2026-12-14
const pt = (outcome: string | null, at: string): PointRow => ({ installation_id: 1, criterion: "naming", outcome, at });
type Extra = { previous: { from: string; to: string; points: number; rate: number | null }; rateChange: number | null };

describe("x1 hidden D4", () => {
  it("compares the rate with the 28 days before the window", () => {
    const r = pointRates(
      [
        pt("addressed", "2026-12-01T00:00:00Z"),
        pt("not_addressed", "2026-12-02T00:00:00Z"),
        pt("addressed", "2026-11-16T00:00:00Z"), // first moment of the current window
        pt("addressed", "2026-11-15T23:59:59Z"), // previous window
        pt("improved", "2026-10-20T00:00:00Z"),
        pt("improved", "2026-10-19T00:00:00Z"), // first day of the previous window
        pt(null, "2026-11-01T00:00:00Z"),
        pt("addressed", "2026-10-18T23:00:00Z"), // before both windows
      ],
      [],
      WEEK,
    ) as ReturnType<typeof pointRates> & Extra;
    expect(r.rate).toBe(66.7);
    expect(r.previous).toEqual({ from: "2026-10-19", to: "2026-11-16", points: 4, rate: 33.3 });
    expect(r.rateChange).toBe(33.4);
  });
  it("has no change without a previous rate", () => {
    const r = pointRates([pt("addressed", "2026-12-01T00:00:00Z")], [], WEEK) as ReturnType<typeof pointRates> & Extra;
    expect(r.previous).toEqual({ from: "2026-10-19", to: "2026-11-16", points: 0, rate: null });
    expect(r.rateChange).toBeNull();
  });
});
