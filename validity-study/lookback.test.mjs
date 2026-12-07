import assert from "node:assert/strict";
import { test } from "node:test";
import { StudyError } from "./errors.mjs";
import { fullLookbackKeys, lookbackRows } from "./lookback.mjs";
import { lookbackGroups } from "./prior-refit.mjs";

test("lookbackRows marks files missing at the window's start as added later", () => {
  const rows = lookbackRows([{ repo: "a/b", path: "old.ts" }, { repo: "a/b", path: "new.ts" }], new Map([["a/b", new Set(["old.ts"])]]));
  assert.deepEqual(rows.map((r) => r.fullLookback), [1, 0]);
  assert.equal(fullLookbackKeys(rows).size, 1);
});

test("lookbackRows refuses a repository without a file list", () => {
  assert.throws(() => lookbackRows([{ repo: "a/b", path: "x.ts" }], new Map()), StudyError);
});

test("lookbackGroups separates untouched old files from new ones", () => {
  const files = [
    { fullLookback: true, priorCommits: 0, fixed: 0 },
    { fullLookback: true, priorCommits: 2, fixed: 1 },
    { fullLookback: false, priorCommits: 1, fixed: 1 },
  ];
  assert.deepEqual(lookbackGroups(files).map((g) => [g.n, g.fixes]), [[1, 0], [1, 1], [1, 1]]);
});
