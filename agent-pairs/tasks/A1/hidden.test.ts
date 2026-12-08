import { describe, expect, it } from "vitest";
import type { FileOutcome } from "../src/feedback";
import { fixPrompt, promptPoints } from "../src/feedback/prompt";
import type { Criterion } from "../src/scoring/rubric";

const crit = (v: number) => ({ cohesion: v, analysability: v, naming: v, error_handling: v, types: v, testability: v, comments: v, dead_code: v, file_length: 5, unchecked_casts: 5 }) as Record<Criterion, number>;
const bad: FileOutcome = { path: "src/a.ts", status: "scored", score: 30, base: null, lines: 100, criteria: crit(2) };

describe("x1 hidden A1", () => {
  it("keeps three points per file in the prompt and the points list", () => {
    const lines = fixPrompt([bad])!.split("\n").filter((l) => l.startsWith("- ") && !l.startsWith("- Gate") && !l.startsWith("- File length"));
    expect(lines).toHaveLength(3);
    expect(promptPoints([bad])).toHaveLength(3);
  });
});
