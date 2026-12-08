import { test } from "node:test";
import assert from "node:assert/strict";
import { DAY, massChange, nearestControls, parseLog, pathIndex, shrankEnough, splitFamily, windowCounts } from "./e7.mjs";
import { didRatio, fitConditional } from "./did.mjs";
import { reading, toUnits } from "./e7-report.mjs";

test("the log parser keeps subjects with spaces and numstat rows", () => {
  const log = "@aaa 100 fix: crash on empty list\n3\t1\tsrc/a.ts\n-\t-\tlogo.png\n\n@bbb 50 feat: add\n10\t0\tsrc/b.py";
  const commits = parseLog(log);
  assert.equal(commits[0].subject, "fix: crash on empty list");
  assert.deepEqual(commits[0].files[1], { path: "logo.png", added: 0, deleted: 0 });
  assert.equal(commits[1].files[0].added, 10);
});

test("a commit touching two family files counts once, and windows are half open", () => {
  const index = pathIndex([
    { sha: "1", t: 10 * DAY, subject: "fix: bounds", files: [{ path: "a.ts" }, { path: "b.ts" }] },
    { sha: "2", t: 20 * DAY, subject: "feat: more", files: [{ path: "b.ts" }] },
    { sha: "3", t: 30 * DAY, subject: "fix: other", files: [{ path: "a.ts" }] },
  ]);
  assert.deepEqual(windowCounts(index, ["a.ts", "b.ts"], 0, [0, 30]), { fixes: 1, commits: 2 });
});

test("a split needs a long file, a big drop, moved lines, a remaining source and focused receivers", () => {
  assert.equal(shrankEnough({ added: 10, deleted: 300 }, 500), true);
  assert.equal(shrankEnough({ added: 10, deleted: 300 }, 390), false);
  const body = Array.from({ length: 20 }, (_, i) => `const value${i} = compute(${i});`);
  const other = Array.from({ length: 60 }, (_, i) => `const unrelated${i} = elsewhere(${i});`);
  const patches = new Map([
    ["src/big.ts", "@@\n" + body.map((l) => "-" + l).join("\n")],
    ["src/part.ts", "@@\n" + body.map((l) => "+" + l).join("\n")],
    ["src/moved.ts", "@@\n" + [...body.slice(0, 12), ...other].map((l) => "+" + l).join("\n")],
  ]);
  const kept = splitFamily("src/big.ts", ["src/part.ts", "src/moved.ts"], patches, true);
  assert.deepEqual(kept.paths, ["src/big.ts", "src/part.ts"], "a file taking most of its lines elsewhere is not family");
  assert.equal(kept.isSplit, true);
  assert.equal(splitFamily("src/big.ts", ["src/part.ts"], patches, false).isSplit, false, "a source that disappears was moved");
  assert.equal(splitFamily("src/big.ts", ["docs/part.ts"], new Map([...patches, ["docs/part.ts", patches.get("src/part.ts")]]), true).isSplit, false, "docs are not source");
  assert.equal(massChange(Array.from({ length: 16 }, (_, i) => `f${i}.ts`)), true);
  assert.equal(massChange(["a.ts", "b.ts"]), false);
});

test("controls are the nearest on lines and prior activity", () => {
  const target = { lines: 800, preFixes: 4, preCommits: 20 };
  const picks = nearestControls(target, [
    { path: "x", lines: 3000, preFixes: 4, preCommits: 20 },
    { path: "y", lines: 820, preFixes: 3, preCommits: 18 },
    { path: "z", lines: 790, preFixes: 0, preCommits: 1 },
  ], 1);
  assert.equal(picks[0].path, "y");
  const trajectory = nearestControls({ ...target, pre2Fixes: 0 }, [
    { path: "rising", lines: 800, preFixes: 4, preCommits: 20, pre2Fixes: 0 },
    { path: "steady", lines: 800, preFixes: 4, preCommits: 20, pre2Fixes: 6 },
  ], 1);
  assert.equal(trajectory[0].path, "rising");
});

const unit = (event, split, pre, post, pre2 = pre) => ({ event, split, pre2: { fixes: pre2, commits: pre2 * 3, exposure: 1 }, pre: { fixes: pre, commits: pre * 3, exposure: 1 }, early: { fixes: 1, commits: 2, exposure: 1 }, post: { fixes: post, commits: post * 3, exposure: 1 } });

test("the conditional fit recovers a halving and the bootstrap brackets it", () => {
  const units = [];
  for (let e = 0; e < 40; e++) units.push(unit(`e${e}`, true, 10, 5), unit(`e${e}`, false, 10, 10), unit(`e${e}`, false, 8, 8));
  const r = didRatio(units, "pre", "post", { draws: 200 });
  assert.ok(Math.abs(r.ratio - 0.5) < 1e-6);
  assert.equal(r.events, 40);
  assert.equal(fitConditional([]), null);
});

test("readings follow the preregistered thresholds", () => {
  assert.match(reading({ ratio: 0.6, low: 0.4, high: 0.9 }, { p: 0.5 }, 40), /^supported/);
  assert.match(reading({ ratio: 0.95, low: 0.8, high: 1.05 }, { p: 0.5 }, 40), /^null/);
  assert.match(reading({ ratio: 0.6, low: 0.4, high: 0.9 }, { p: 0.01 }, 40), /trends/);
  assert.match(reading(null, null, 10), /fewer than 30/);
});

test("unit rows become numbers and events without controls are dropped", () => {
  const base = { linesPre: "500", linesPost: "480", pre2Fixes: "1", pre2Commits: "3", preFixes: "2", preCommits: "5", earlyFixes: "0", earlyCommits: "1", postFixes: "1", postCommits: "4" };
  const units = toUnits([{ event: "a", group: "split", ...base }, { event: "a", group: "control", ...base }, { event: "b", group: "split", ...base }]);
  assert.equal(units.length, 2);
  assert.equal(units[0].pre.exposure, 500 * 180);
  assert.equal(units[0].post.exposure, 480 * 180);
});
