import { describe, expect, it } from "vitest";
import type { FileOutcome } from "../src/feedback";
import { promptPoints } from "../src/feedback/prompt";
import type { Criterion } from "../src/scoring/rubric";

const crit = (v: number, over: Partial<Record<Criterion, number>> = {}) => ({ cohesion: v, analysability: v, naming: v, error_handling: v, types: v, testability: v, comments: v, dead_code: v, file_length: 5, unchecked_casts: 5, ...over }) as Record<Criterion, number>;
const low: FileOutcome = { path: "src/low.ts", status: "scored", score: 30, base: null, lines: 100, criteria: crit(4.2, { naming: 2, types: 3 }) };
const mid: FileOutcome = { path: "src/mid.ts", status: "scored", score: 45, base: null, lines: 100, criteria: crit(4.2, { cohesion: 1.5 }) };

describe("x1 hidden A3", () => {
  it("gives each point the 1-based position of its file in the prompt", () => {
    const points = promptPoints([mid, low]);
    expect(points.map((p) => [p.path, p.section])).toEqual([["src/low.ts", 1], ["src/low.ts", 1], ["src/mid.ts", 2]]);
    expect(points.map((p) => p.rank)).toEqual([1, 2, 3]);
  });
});
