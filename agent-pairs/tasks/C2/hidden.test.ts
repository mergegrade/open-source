import { describe, expect, it } from "vitest";
import { liftLine } from "../src/metrics/weekly-markdown";

describe("x1 hidden C2", () => {
  it("says nothing was re-graded", () => {
    expect(liftLine({ regraded: 0, lifted: 0, share: null, medianLift: null })).toBe("재채점 없음");
    expect(liftLine({ regraded: 33, lifted: 16, share: 48.5, medianLift: 1.2 })).toBe("16/33 PR (48.5%), 중앙값 +1.2점");
  });
});
