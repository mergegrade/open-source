import { describe, expect, it } from "vitest";
import { pointRates, type PointRow } from "../src/metrics/point-rates";
import { weekFrom } from "../src/metrics/weekly";

const WEEK = weekFrom("2026-12-07"); // ends 2026-12-14
const row = (criterion: string, outcome: string | null, at: string): PointRow => ({ installation_id: 1, criterion, outcome, at });

describe("x1 hidden D1", () => {
  it("counts pending points older than 14 days as stale, overall and by criterion", () => {
    const r = pointRates(
      [
        row("naming", null, "2026-11-20T00:00:00Z"), // stale
        row("naming", null, "2026-11-29T23:00:00Z"), // stale (more than 14 days before 12-14)
        row("types", null, "2026-11-25T00:00:00Z"), // stale
        row("cohesion", null, "2026-11-22T00:00:00Z"), // stale
        row("types", null, "2026-12-10T00:00:00Z"), // pending, not stale
        row("naming", null, "2026-11-30T00:00:00Z"), // exactly 14 days: not stale
        row("naming", "addressed", "2026-11-18T00:00:00Z"), // judged: not stale
        row("types", null, "2026-10-01T00:00:00Z"), // before the window
      ],
      [],
      WEEK,
    ) as ReturnType<typeof pointRates> & { stale: number; staleByCriterion: { criterion: string; stale: number }[] };
    expect(r.pending).toBe(6);
    expect(r.stale).toBe(4);
    expect(r.staleByCriterion).toEqual([
      { criterion: "naming", stale: 2 },
      { criterion: "cohesion", stale: 1 },
      { criterion: "types", stale: 1 },
    ]);
  });
  it("reports no stale points when nothing is pending", () => {
    const r = pointRates([row("naming", "improved", "2026-11-20T00:00:00Z")], [], WEEK) as ReturnType<typeof pointRates> & { stale: number; staleByCriterion: unknown[] };
    expect(r.stale).toBe(0);
    expect(r.staleByCriterion).toEqual([]);
  });
});
