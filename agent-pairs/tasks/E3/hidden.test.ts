import { describe, expect, it } from "vitest";
import { renderCheck, renderComment, type PrView } from "../src/feedback/render";
import type { FileOutcome } from "../src/feedback/score";
import type { Criterion } from "../src/scoring/rubric";

const crit = (v: number) => ({ cohesion: v, analysability: v, naming: v, error_handling: v, types: v, testability: v, comments: v, dead_code: v, file_length: 5, unchecked_casts: 5 }) as Record<Criterion, number>;
const good: FileOutcome = { path: "src/a.ts", status: "scored", score: 90, base: null, lines: 50, criteria: crit(4.5) };
const un = (path: string, reason?: string): FileOutcome => ({ path, status: "unscored", lines: 10, ...(reason ? { reason } : {}) });
const view = (files: FileOutcome[]): PrView => ({ tests: { kind: "no_workflow", setupUrl: "https://x.test/app" }, repo: "acme/shop", baseRef: "main", detailsUrl: "https://x.test/runs/9", files, overflow: 0, repoScore: null });

describe("x1 hidden E3", () => {
  it("groups unscored reasons under the table instead of repeating them", () => {
    const files = [good, un("x.min.js", "too_long"), un("y.js", "truncated"), un("z.bin", "binary"), un("w.ts"), un("v.wasm", "binary"), un("u.ts", "empty")];
    for (const text of [renderComment(view(files)), renderCheck(view(files)).summary]) {
      const lines = text.split("\n");
      expect(lines).toContain("| `x.min.js` | not scored | | |");
      expect(lines).toContain("| `w.ts` | not scored | | |");
      expect(text).not.toContain("| too long for the judge |");
      const last = lines.map((l) => l.startsWith("|")).lastIndexOf(true);
      expect(lines.slice(last + 1, last + 4)).toEqual(["", "Not scored: 2 binary, 2 too long for the judge, 1 empty, 1 unknown reason.", ""]);
    }
  });
  it("adds nothing when every file was scored", () => {
    expect(renderComment(view([good]))).not.toContain("Not scored:");
    expect(renderCheck(view([good])).summary).not.toContain("Not scored:");
  });
});
