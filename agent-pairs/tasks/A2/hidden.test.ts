import { describe, expect, it } from "vitest";
import type { FileOutcome } from "../src/feedback";
import { fixPrompt } from "../src/feedback/prompt";
import type { Criterion } from "../src/scoring/rubric";

const crit = (v: number, over: Partial<Record<Criterion, number>> = {}) => ({ cohesion: v, analysability: v, naming: v, error_handling: v, types: v, testability: v, comments: v, dead_code: v, file_length: 5, unchecked_casts: 5, ...over }) as Record<Criterion, number>;
const a: FileOutcome = { path: "src/a.ts", status: "scored", score: 30, base: null, lines: 500, criteria: crit(4.2, { error_handling: 1.3, types: 3, file_length: 2 }) };
const b: FileOutcome = { path: "src/b.ts", status: "scored", score: 40, base: null, lines: 100, criteria: crit(4.2, { naming: 2 }) };

describe("x1 hidden A2", () => {
  it("numbers points per file and leaves the other lines alone", () => {
    const p = fixPrompt([a, b], "attention", [{ path: "src/a.ts", score: 30, required: 70, why: "new file" }])!;
    expect(p).toMatch(/^- 1\. Error handling \(1\.3\/5\)\. Now: /m);
    expect(p).toMatch(/^- 2\. Types \(3\.0\/5\)\. Now: /m);
    expect(p).toMatch(/^- 1\. Naming \(2\.0\/5\)\. Now: /m);
    expect(p).toMatch(/^- Gate: reach 70\.0/m);
    expect(p).toMatch(/^- File length: /m);
    expect(p).not.toMatch(/^- 3\./m);
  });
});
