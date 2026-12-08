import { describe, expect, it } from "vitest";
import { renderCheck, renderComment, type PrView } from "../src/feedback/render";
import type { FileOutcome } from "../src/feedback/score";
import type { Criterion } from "../src/scoring/rubric";

const crit = (v: number) => ({ cohesion: v, analysability: v, naming: v, error_handling: v, types: v, testability: v, comments: v, dead_code: v, file_length: 5, unchecked_casts: 5 }) as Record<Criterion, number>;
const file = (path: string, score: number, lines: number, v = 4.5): FileOutcome => ({ path, status: "scored", score, base: null, lines, criteria: crit(v) });
const view = (files: FileOutcome[]): PrView => ({ tests: { kind: "no_workflow", setupUrl: "https://x.test/app" }, repo: "acme/shop", baseRef: "main", detailsUrl: "https://x.test/runs/9", files, overflow: 0, repoScore: null });
const tableOf = (text: string) => text.split("\n").filter((l) => l.startsWith("|"));

describe("x1 hidden E1", () => {
  it("adds a Lines column and orders equal scores by path, in the comment and the check", () => {
    const files = [file("src/b.ts", 90, 120), file("src/a.ts", 90, 30), { path: "big.min.js", status: "unscored" as const, lines: 9000, reason: "too_long" }];
    for (const text of [renderComment(view(files)), renderCheck(view(files)).summary]) {
      expect(tableOf(text)).toEqual([
        "| File | Grade | Lines | vs main | Weakest |",
        "|---|---|---|---|---|",
        "| `big.min.js` | not scored | 9000 | | too long for the judge |",
        "| `src/a.ts` | A 90.0 | 30 | new | cohesion 4.5, readability 4.5 |",
        "| `src/b.ts` | A 90.0 | 120 | new | cohesion 4.5, readability 4.5 |",
      ]);
    }
  });
  it("says how many left-out files need attention", () => {
    const many = Array.from({ length: 28 }, (_, i) => file(`src/f${String(i).padStart(2, "0")}.ts`, 95, 10));
    many.push(file("src/weak.ts", 95, 10, 2)); // needs attention (criteria at 2) but sorts with the 95s
    const rows = (files: FileOutcome[]) => tableOf(renderComment(view(files)));
    const last = rows(many).at(-1);
    // "need" or "needs": the task text does not fix the singular form
    expect(last).toMatch(/^\| … 4 more \(1 needs? attention\) in \[details\]\(https:\/\/x\.test\/runs\/9\) \| \| \| \| \|$/);
    expect(tableOf(renderCheck(view(many)).summary).at(-1)).toBe(last);
    expect(rows(many.slice(0, 27)).at(-1)).toBe("| … 2 more in [details](https://x.test/runs/9) | | | | |");
  });
});
