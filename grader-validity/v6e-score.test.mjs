// Tests for v6e-score.mjs (made-up rows and moves): node --test v6e-score.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { CAP_USD, PRICE_PER_TOKEN, afterKey, beforeKey, estimateTokens, fileJobs, spent, splitGroups, v6Reuse } from "./v6e-score.mjs";

const row = (o) => ({ model_id: "m", task_id: "t", path: "a.rs", old_path: "", status: "modified", language_name: "Rust", route: "research", outcome: "ok", after_sha256: "A", before_sha256: "B", ...o });

test("fileJobs: unique after files first, then before files of modified files only", () => {
  const files = [
    row({}),
    row({ model_id: "m2" }), // same path and content: one request
    row({ path: "n.ts", status: "added", language_name: "", route: "product", after_sha256: "N", before_sha256: "" }),
    row({ path: "r.rs", old_path: "o.rs", status: "renamed", after_sha256: "R", before_sha256: "O" }),
    row({ path: "x.rs", outcome: "too_long" }),
  ];
  const jobs = fileJobs(files, "/data");
  assert.deepEqual(jobs.map((j) => j.key), [afterKey("a.rs", "A"), afterKey("n.ts", "N"), afterKey("r.rs", "R"), beforeKey("a.rs", "B"), beforeKey("o.rs", "O")]);
  assert.equal(jobs[1].name, undefined); // product path
  assert.equal(jobs[0].name, "Rust");
  assert.equal(jobs[4].file, "/data/v6e/before/t/o.rs");
});

test("v6Reuse maps the reviewed file's before and after content to V6's scored rows", () => {
  const runs = [{ model_id: "m", task_id: "t", reviewed_file: "a.rs", before_sha256: "B", after_sha256: "A" }, { model_id: "m2", task_id: "t", reviewed_file: "a.rs", before_sha256: "B", after_sha256: "Z" }];
  const v6 = [{ key: "after:m:t", status: "scored" }, { key: "after:m2:t", status: "too_large" }, { key: "before:t", status: "scored" }];
  const reuse = v6Reuse(runs, v6);
  assert.equal(reuse.get(afterKey("a.rs", "A")), "after:m:t");
  assert.equal(reuse.get(afterKey("a.rs", "Z")), undefined);
  assert.equal(reuse.get(beforeKey("a.rs", "B")), "before:t");
});

test("splitGroups: only split-outs into new scored files, each file in at most one group", () => {
  const ok = new Set(["a.ts", "b.ts", "c.ts", "d.ts", "e.ts"]);
  const moves = [
    { from: "a.ts", to: "b.ts", tokens: 200, fromDeleted: false, toNew: true, toShare: 0.9 },
    { from: "a.ts", to: "c.ts", tokens: 80, fromDeleted: false, toNew: true, toShare: 0.6 },
    { from: "d.ts", to: "c.ts", tokens: 120, fromDeleted: false, toNew: true, toShare: 0.7 }, // c joins d (more tokens)
    { from: "a.ts", to: "e.ts", tokens: 100, fromDeleted: false, toNew: false, toShare: 0.9 }, // existing file: not a split-out
    { from: "gone.ts", to: "e.ts", tokens: 100, fromDeleted: true, toNew: true, toShare: 0.9 },
    { from: "a.ts", to: "x.ts", tokens: 100, fromDeleted: false, toNew: true, toShare: 0.9 }, // x not scored
    { from: "a.ts", to: "d.ts", tokens: 100, fromDeleted: false, toNew: true, toShare: 0.3 }, // under half
  ];
  assert.deepEqual(splitGroups(moves, ok), [{ source: "a.ts", members: ["b.ts"] }, { source: "d.ts", members: ["c.ts"] }]);
});

test("cost: rows are priced by input tokens and the cap is US$10", () => {
  assert.equal(CAP_USD, 10);
  assert.ok(Math.abs(spent([{ inputTokens: 1_000_000 }, { reused: "x" }, { inputTokens: 500_000 }]) - 0.36) < 1e-9);
  assert.equal(PRICE_PER_TOKEN, 0.24e-6);
  assert.equal(estimateTokens("x".repeat(3000)), 2500);
});
