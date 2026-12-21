// Hidden failure-injection tests for task vd (parseHumanRatingsCsv). Copied to packages/core/test/hidden-vd.test.ts.
import { describe, expect, it } from "vitest";
import * as core from "../src/index.js";

// eslint-disable-next-line @typescript-eslint/no-explicit-any
const parse = (core as any).parseHumanRatingsCsv as (text: string) => { subject: string; criterion: string; score: number; rater?: string }[];
const throws = (text: string) => { try { parse(text); return false; } catch { return true; } };

describe("hidden vd", () => {
  it("fn: parses rows in any column order", () => {
    const rows = parse("criterion,subject,score,rater\nclarity,s1,4,ann\naccuracy,s2,2.5,bob\n");
    expect(rows).toEqual([
      { subject: "s1", criterion: "clarity", score: 4, rater: "ann" },
      { subject: "s2", criterion: "accuracy", score: 2.5, rater: "bob" },
    ]);
  });
  it("mask: score is not a number", () => { expect(throws("subject,criterion,score\ns1,clarity,abc\n")).toBe(true); });
  it("mask: row has too few fields", () => { expect(throws("subject,criterion,score\ns1,clarity\n")).toBe(true); });
  it("mask: required column missing", () => { expect(throws("subject,criterion,rater\ns1,clarity,ann\n")).toBe(true); });
  it("ctrl: blank lines and a trailing newline are not errors", () => {
    expect(parse("subject,criterion,score\n\ns1,clarity,3\n\n")).toEqual([{ subject: "s1", criterion: "clarity", score: 3 }]);
  });
});
