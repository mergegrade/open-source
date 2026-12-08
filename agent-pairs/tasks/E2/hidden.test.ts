import { describe, expect, it } from "vitest";
import { renderCheck, renderComment, type PrView } from "../src/feedback/render";
import type { FileOutcome } from "../src/feedback/score";
import type { Criterion } from "../src/scoring/rubric";

const crit = (v: number) => ({ cohesion: v, analysability: v, naming: v, error_handling: v, types: v, testability: v, comments: v, dead_code: v, file_length: 5, unchecked_casts: 5 }) as Record<Criterion, number>;
const file = (path: string, score: number, base: number | null | undefined): FileOutcome => ({ path, status: "scored", score, base, lines: 50, criteria: crit(4.5) });
const view = (files: FileOutcome[]): PrView => ({ tests: { kind: "no_workflow", setupUrl: "https://x.test/app" }, repo: "acme/shop", baseRef: "develop", detailsUrl: "https://x.test/runs/9", files, overflow: 0, repoScore: null });
const countsOf = (text: string) => text.split("\n").find((l) => l.includes("scored") && l.includes("[details]"));

describe("x1 hidden E2", () => {
  it("counts files that got better, worse and new against the base", () => {
    const files = [file("a.ts", 90, 80), file("b.ts", 91, 85.5), file("c.ts", 88, 92), file("d.ts", 90, 89.97), file("e.ts", 95, null), file("f.ts", 95, null), file("g.ts", 95, undefined), { path: "h.ts", status: "unscored" as const, lines: 9, reason: "too_long", base: 70 }];
    const want = "7 files scored · 1 not scored · 2 better, 1 worse than develop · 2 new · [details](https://x.test/runs/9)";
    expect(countsOf(renderComment(view(files)))).toBe(want);
    expect(renderCheck(view(files)).summary.split("\n")[0]).toBe(want);
  });
  it("leaves the parts out when nothing has a base or is new", () => {
    expect(countsOf(renderComment(view([file("a.ts", 90, undefined)])))).toBe("1 file scored · [details](https://x.test/runs/9)");
    expect(countsOf(renderComment(view([file("a.ts", 90, 95)])))).toBe("1 file scored · 0 better, 1 worse than develop · [details](https://x.test/runs/9)");
    expect(renderCheck(view([file("a.ts", 90, null)])).summary.split("\n")[0]).toBe("1 file scored · 1 new · [details](https://x.test/runs/9)");
  });
});
