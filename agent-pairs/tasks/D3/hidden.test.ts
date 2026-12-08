import { describe, expect, it } from "vitest";
import { pointRates, type PointRow } from "../src/metrics/point-rates";
import { weekFrom } from "../src/metrics/weekly";

const WEEK = weekFrom("2026-12-07");
const IN = "2026-12-08T00:00:00Z";
const pts = (criterion: string, outcome: string, n: number, at = IN): PointRow[] => Array.from({ length: n }, () => ({ installation_id: 1, criterion, outcome, at }));
const ans = (criterion: string, vote: string, n: number, at = IN) => Array.from({ length: n }, () => ({ installation_id: 1, criterion, vote, at }));
type Attention = { reword: { criterion: string; share: number }[]; lowRate: { criterion: string; rate: number }[] };

describe("x1 hidden D3", () => {
  it("lists criteria to reword and criteria rarely addressed", () => {
    const r = pointRates(
      [
        ...pts("naming", "not_addressed", 5), // 0% of 5 -> low
        ...pts("types", "addressed", 1), ...pts("types", "improved", 5), // 16.7% of 6 -> low
        ...pts("cohesion", "addressed", 1), ...pts("cohesion", "not_addressed", 3), // only 4 changed
        ...pts("comments", "addressed", 1), ...pts("comments", "not_addressed", 4), // 20%: not below
        ...pts("dead_code", "untouched", 9), // nothing changed
        ...pts("testability", "not_addressed", 6, "2026-10-01T00:00:00Z"), // outside the window
      ],
      [],
      WEEK,
      [
        ...ans("naming", "not_useful", 1), ...ans("naming", "useful", 4), // 20% of 5
        ...ans("types", "not_useful", 3), ...ans("types", "useful", 3), // 50% of 6
        ...ans("cohesion", "not_useful", 2), ...ans("cohesion", "useful", 2), // only 4
        ...ans("comments", "not_useful", 1), ...ans("comments", "useful", 9), // 10%: not over
        ...ans("errors", "not_useful", 2), ...ans("errors", "useful", 8), // 20% of 10
      ],
    ) as ReturnType<typeof pointRates> & { attention: Attention };
    expect(r.attention).toEqual({
      reword: [{ criterion: "types", share: 50 }, { criterion: "errors", share: 20 }, { criterion: "naming", share: 20 }],
      lowRate: [{ criterion: "naming", rate: 0 }, { criterion: "types", rate: 16.7 }],
    });
  });
  it("is empty with nothing to flag", () => {
    const r = pointRates([], [], WEEK) as ReturnType<typeof pointRates> & { attention: Attention };
    expect(r.attention).toEqual({ reword: [], lowRate: [] });
  });
});
