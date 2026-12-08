import { describe, expect, it } from "vitest";
import { pointRates, type PointRow } from "../src/metrics/point-rates";
import { weekFrom } from "../src/metrics/weekly";

const WEEK = weekFrom("2026-12-07");
const IN = "2026-12-08T00:00:00Z";
const OUT = "2026-10-01T00:00:00Z";
const pt = (installation_id: number, outcome: string | null, at = IN): PointRow => ({ installation_id, criterion: "naming", outcome, at });
const re = (installation_id: number, read_at = IN) => ({ installation_id, plus_one: 1, minus_one: 0, other: 0, read_at });
const an = (installation_id: number, vote: string, at = IN) => ({ installation_id, criterion: "naming", vote, at });
type Row = { installationId: number; points: number; rate: number | null; prs: number; notUsefulShare: number | null };

describe("x1 hidden D2", () => {
  it("breaks points, reactions and answers down by installation", () => {
    const r = pointRates(
      [pt(7, "addressed"), pt(7, "not_addressed"), pt(7, "improved"), pt(7, null), pt(3, "untouched"), pt(3, "addressed"), pt(9, "addressed", OUT)],
      [re(3), re(3), re(12), re(9, OUT)],
      WEEK,
      [an(7, "not_useful"), an(7, "useful"), an(7, "useful"), an(7, "useful"), an(12, "useful"), an(5, "not_useful", OUT)],
    ) as ReturnType<typeof pointRates> & { byInstallation: Row[] };
    expect(r.byInstallation).toEqual([
      { installationId: 3, points: 2, rate: 100, prs: 2, notUsefulShare: null },
      { installationId: 7, points: 4, rate: 33.3, prs: 0, notUsefulShare: 25 },
      { installationId: 12, points: 0, rate: null, prs: 1, notUsefulShare: 0 },
    ]);
    expect(r.points).toBe(6);
  });
  it("is empty with nothing in the window", () => {
    const r = pointRates([pt(1, "addressed", OUT)], [], WEEK) as ReturnType<typeof pointRates> & { byInstallation: Row[] };
    expect(r.byInstallation).toEqual([]);
  });
});
