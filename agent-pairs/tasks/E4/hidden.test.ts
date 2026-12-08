import { describe, expect, it } from "vitest";
import { renderCheck, renderComment, type PrView } from "../src/feedback/render";
import type { FileOutcome } from "../src/feedback/score";
import type { Criterion } from "../src/scoring/rubric";

const crit = (v: number, over: Partial<Record<Criterion, number>> = {}) => ({ cohesion: v, analysability: v, naming: v, error_handling: v, types: v, testability: v, comments: v, dead_code: v, file_length: 5, unchecked_casts: 5, ...over }) as Record<Criterion, number>;
const view = (files: FileOutcome[]): PrView => ({ tests: { kind: "no_workflow", setupUrl: "https://x.test/app" }, repo: "acme/shop", baseRef: "main", detailsUrl: "https://x.test/runs/9", files, overflow: 0, repoScore: null });
const weak: FileOutcome = { path: "src/weak.ts", status: "scored", score: 52, base: null, lines: 80, criteria: crit(4, { naming: 1.5, cohesion: 2.5, types: 3, comments: 2 }) };
const fine: FileOutcome = { path: "src/fine.ts", status: "scored", score: 91, base: null, lines: 80, criteria: crit(4.5, { types: 4 }) };
const lowButFine: FileOutcome = { path: "src/edge.ts", status: "scored", score: 88, base: null, lines: 80, criteria: crit(4.5, { dead_code: 2.4 }) };

describe("x1 hidden E4", () => {
  it("shows three weakest criteria for files that need attention, bolding those at 2 or below", () => {
    for (const text of [renderComment(view([weak, fine, lowButFine])), renderCheck(view([weak, fine, lowButFine])).summary]) {
      const rows = text.split("\n").filter((l) => l.startsWith("| `"));
      expect(rows).toEqual([
        "| `src/weak.ts` | D 52.0 | new | **naming 1.5**, **comments 2.0**, cohesion 2.5 |",
        "| `src/edge.ts` | B 88.0 | new | dead code 2.4, cohesion 4.5 |",
        "| `src/fine.ts` | A 91.0 | new | types 4.0, cohesion 4.5 |",
      ]);
    }
  });
});
