// Tests for H17 step 1's duplicate finder and decision (made-up code only).
import { test } from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { mkdtempSync, mkdirSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { findDuplicates, isTest, parseHunks } from "./h17-dup.mjs";
import { decide, reviewList, wilson } from "./h17-run.mjs";

/** A made-up function of about 12 lines (well over 60 tokens). */
function fn(name) {
  return `export function ${name}(items: number[], limit: number): number {
  let total = 0;
  for (const item of items) {
    if (item > limit) {
      total += item * 2 - limit;
    } else if (item < 0) {
      total -= Math.abs(item) + 1;
    } else {
      total += item;
    }
  }
  return Math.round(total / Math.max(items.length, 1));
}
`;
}
const other = (name) => `export const ${name} = (s: string) => s.trim().toLowerCase();\n`;
const pyFn = `def score(items, limit):\n    total = 0\n    for item in items:\n        if item > limit:\n            total += item * 2 - limit\n        elif item < 0:\n            total -= abs(item) + 1\n        else:\n            total += item\n    return round(total / max(len(items), 1))\n`;

/** Run a change in a throwaway repository; returns findDuplicates' result. */
function change(before, after) {
  const dir = mkdtempSync(join(tmpdir(), "h17t-"));
  const g = (...a) => execFileSync("git", a, { cwd: dir, encoding: "utf8" });
  g("init", "-q");
  g("config", "user.email", "t@example.com");
  g("config", "user.name", "t");
  const write = (files) => {
    g("rm", "-rq", "--ignore-unmatch", ".");
    for (const [p, text] of Object.entries(files)) {
      mkdirSync(dirname(join(dir, p)), { recursive: true });
      writeFileSync(join(dir, p), text);
    }
    g("add", "-A");
    g("commit", "-qm", "x", "--allow-empty");
    return g("rev-parse", "HEAD").trim();
  };
  const base = write(before);
  const head = write(after);
  const diff = parseHunks(g("diff", "--no-color", "-U0", "-M", base, head));
  return findDuplicates(diff, Object.entries(before).map(([path, text]) => ({ path, lines: text.split("\n") })));
}

test("a copy of an existing function into another file is one block", () => {
  const r = change({ "src/a.ts": other("x") + fn("calc") }, { "src/a.ts": other("x") + fn("calc"), "src/c.ts": other("y") + fn("calcAgain") });
  assert.equal(r.blocks.length, 1);
  assert.equal(r.blocks[0].kind, "src");
  assert.equal(r.blocks[0].path, "src/c.ts");
  assert.equal(r.blocks[0].basePath, "src/a.ts");
  assert.equal(r.blocks[0].headStart, 2);
  assert.ok(r.blocks[0].tokens >= 60);
});

test("a move (removed from the old file) is not a duplicate", () => {
  const r = change({ "src/a.ts": other("x") + fn("calc") }, { "src/a.ts": other("x"), "src/c.ts": fn("calc") });
  assert.equal(r.blocks.length, 0);
});

test("a copy within the same file is not counted", () => {
  const r = change({ "src/a.ts": fn("calc") }, { "src/a.ts": fn("calc") + other("z") + fn("calc2") });
  assert.equal(r.blocks.length, 0);
});

test("test files: copies into tests count as test, copies from tests into source do not count", () => {
  const intoTest = change({ "src/a.ts": fn("calc") }, { "src/a.ts": fn("calc"), "src/a.test.ts": other("t") + fn("calcT") });
  assert.deepEqual(intoTest.blocks.map((b) => b.kind), ["test"]);
  const fromTest = change({ "test/helpers.ts": fn("calc") }, { "test/helpers.ts": fn("calc"), "src/b.ts": fn("calcB") });
  assert.equal(fromTest.blocks.length, 0);
  assert.ok(isTest("pkg/tests/test_x.py") && isTest("a/__tests__/b.tsx") && isTest("conftest.py") && !isTest("src/testing-library.ts"));
});

test("other language families and generated files are left out", () => {
  const py = change({ "a.py": pyFn, "b.ts": fn("calc") }, { "a.py": pyFn, "b.ts": fn("calc"), "c.py": "\n" + pyFn.replace("score", "score2") });
  assert.equal(py.blocks.length, 1);
  assert.equal(py.blocks[0].basePath, "a.py");
  const gen = change({ "src/a.ts": fn("calc") }, { "src/a.ts": fn("calc"), "dist/a.js": fn("calc") });
  assert.equal(gen.blocks.length, 0);
  const vend = change({ "vendor/a.ts": fn("calc") }, { "vendor/a.ts": fn("calc"), "src/b.ts": fn("calc") });
  assert.equal(vend.blocks.length, 0);
});

test("a renamed file is the same file", () => {
  const r = change({ "src/a.ts": fn("calc") + other("q") }, { "src/b.ts": fn("calc") + other("q") + other("r") });
  assert.equal(r.blocks.length, 0);
});

test("review list: one block per PR, its largest, seeded and capped", () => {
  const blocks = [];
  for (let i = 0; i < 200; i++) blocks.push({ repo: "o/r", pr: String(i), kind: "src", tokens: "70" }, { repo: "o/r", pr: String(i), kind: "src", tokens: "90" });
  blocks.push({ repo: "o/r", pr: "999", kind: "test", tokens: "500" });
  const a = reviewList(blocks);
  assert.equal(a.length, 150);
  assert.ok(a.every((b) => b.tokens === "90" && b.pr !== "999"));
  assert.equal(new Set(a.map((b) => b.pr)).size, 150);
  assert.deepEqual(a.map((b) => b.pr), reviewList(blocks).map((b) => b.pr));
  assert.equal(a.filter((b) => b.overlap).length, 40);
});

test("decision: rate × precision against 5%, lower precision when readers disagree", () => {
  const prs = Array.from({ length: 100 }, (_, i) => ({ status: "ok", blocks_src: i < 20 ? "1" : "0" }));
  const review = Array.from({ length: 20 }, (_, i) => ({ n: String(i + 1), verdict: i < 6 ? "call" : "no" }));
  const d = decide(prs, review, []);
  assert.equal(d.rate, 0.2);
  assert.equal(d.precision, 0.3);
  assert.ok(Math.abs(d.product - 0.06) < 1e-9);
  assert.equal(d.keepHint, true);
  const cloud = Array.from({ length: 10 }, (_, i) => ({ n: String(i + 1), verdict: "no" }));
  const d2 = decide(prs, review, cloud);
  assert.equal(d2.agreement, 0.4);
  assert.equal(d2.stable, false);
  assert.equal(d2.product, 0);
  assert.equal(d2.keepHint, false);
  const [lo, hi] = wilson(5, 10);
  assert.ok(lo < 0.5 && hi > 0.5);
});
