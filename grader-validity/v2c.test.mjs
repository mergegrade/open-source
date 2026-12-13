// Tests for the V2c scripts (made-up data): node --test v2c.test.mjs
import assert from "node:assert/strict";
import test from "node:test";
import { finished } from "./v2c-mine.mjs";
import { cutRefactors, header, renumber } from "./v2c-aside.mjs";
import { auditCheck, splitOuts } from "./v2c-sample.mjs";
import { checkJobs, parseKey } from "./v2c-score.mjs";
import { direction } from "./v2c-analyze.mjs";
import { agreement, itemText, kappa, parseTable, sections, split } from "./v2c-label.mjs";
import { reasonOut, shuffled } from "./v2c-repos.mjs";
import { rng } from "./sample.mjs";
import { pairs } from "./v2-sample.mjs";

test("repositories used before, or named as lists and lessons, are left out", () => {
  const used = new Set(["a/b"]);
  const r = (full_name, more = {}) => ({ full_name, fork: false, archived: false, private: false, ...more });
  assert.equal(reasonOut(r("A/B"), used), "used before");
  assert.equal(reasonOut(r("x/Awesome-things"), used), "name");
  assert.equal(reasonOut(r("awesome-org/tool"), used), "");
  assert.equal(reasonOut(r("x/y", { archived: true }), used), "fork, archived or private");
});

test("the seeded order is repeatable", () => {
  const xs = Array.from({ length: 50 }, (_, i) => i);
  assert.deepEqual(shuffled(xs, rng(1)), shuffled(xs, rng(1)));
  assert.notDeepEqual(shuffled(xs, rng(1)), xs);
});

test("mining stops at 600 refactors (Amendment 2) or 200 repositories", () => {
  assert.equal(finished(10, 599), false);
  assert.equal(finished(10, 600), true);
  assert.equal(finished(200, 5), true);
});

test("pairs() keeps V2's default cap and takes a larger one", () => {
  const rows = [];
  for (let i = 0; i < 300; i++) for (const group of ["refactor", "control"]) rows.push({ repo: `r${i % 60}`, sha: `${group}${i}`, path: "a.ts", group, linesBefore: "100", linesAfter: "100", added: "10", deleted: "10" });
  assert.equal(pairs(rows, rng(1)).length, 200);
  assert.equal(pairs(rows, rng(1), 400).length, 300);
});

test("the labeller's table must answer every item once", () => {
  const { labels } = parseTable("| item | Y/N | reason |\n|---|---|---|\n| 1 | Y | a | b |\n| 2 | **N** | c |", ["1", "2"]);
  assert.deepEqual([...labels], [["1", "Y"], ["2", "N"]]);
  assert.throws(() => parseTable("| 1 | Y | a |", ["1", "2"]), /missing 2/);
  assert.throws(() => parseTable("| 1 | Y | a |\n| 1 | N | a |", ["1"]), /twice/);
});

test("sections() cuts a prompt back into the items it was built from", () => {
  const it = (item) => ({ item, subject: `refactor ${item}`, path: `f${item}.ts`, repo: "a/b" });
  const text = `header\n${itemText(it("7"), "-a\n+b")}\n${itemText(it("8"), "-c\n+## Item 9")}`;
  const s = sections(text);
  assert.deepEqual([...s.keys()], ["7", "8"]);
  assert.equal(s.get("7"), itemText(it("7"), "-a\n+b"));
});

test("agreement and kappa", () => {
  const a = new Map([["1", "Y"], ["2", "N"], ["3", "Y"], ["4", "N"]]);
  const b = new Map([["1", "Y"], ["2", "N"], ["3", "N"], ["4", "N"]]);
  assert.equal(agreement(a, b).share, 0.75);
  assert.equal(kappa(a, b), 0.5);
});

test("a file change is a split-out when a new file took at least half its tokens from it", () => {
  const s = splitOuts([
    { repo: "a/b", sha: "1", from: "x.ts", to: "y.ts", fromDeleted: "false", toShare: "0.8" },
    { repo: "a/b", sha: "2", from: "x.ts", to: "y.ts", fromDeleted: "false", toShare: "0.3" },
    { repo: "a/b", sha: "3", from: "x.ts", to: "y.ts", fromDeleted: "true", toShare: "0.9" },
  ]);
  assert.deepEqual([...s], ["a/b@1:x.ts"]);
});

test("score keys parse back, and the engine check draws 30 scored versions", () => {
  assert.deepEqual(parseKey("o/r@abc:src/a:b.ts"), { repo: "o/r", sha: "abc", path: "src/a:b.ts" });
  const v = Array.from({ length: 40 }, (_, i) => ({ key: `o/r@${i}:a.ts`, before: { status: "scored", score: i }, after: { status: i % 2 ? "scored" : "unscored", score: i } }));
  const jobs = checkJobs(v);
  assert.equal(jobs.length, 30);
  assert.ok(jobs.every((j) => j.side === "before" || Number(parseKey(j.key).sha) % 2 === 1));
});

test("direction reading", () => {
  assert.equal(direction({ ci: [0.01, 0.3], diff: 0.2 }), "confirmed");
  assert.equal(direction({ ci: [0.01, 0.3], diff: 0.1 }), "confirmed, below the preregistered size");
  assert.equal(direction({ ci: [-0.01, 0.3], diff: 0.2 }), "not confirmed");
});

test("the tuning and test halves split each Aside label in two", () => {
  const items = Array.from({ length: 239 }, (_, i) => ({ item: String(i + 1) }));
  const aside = new Map(items.map((it, i) => [it.item, i < 103 ? "Y" : "N"]));
  const s = split(items, aside, rng(5));
  const count = (h, v) => s.filter((r) => r.half === h && aside.get(r.item) === v).length;
  assert.deepEqual([count("tune", "Y"), count("test", "Y"), count("tune", "N"), count("test", "N")], [52, 51, 68, 68]);
});

test("cutting keeps the first refactors in order and every control", () => {
  const rows = ["refactor", "control", "refactor", "refactor", "control"].map((group, i) => ({ group, i }));
  assert.deepEqual(cutRefactors(rows, 2).map((r) => r.i), [0, 1, 2, 4]);
});

test("V2b sections are renumbered and the header keeps V2b's question", () => {
  assert.equal(renumber("## Item 17\n\nCommit subject: x\n", 5), "## Item 5\n\nCommit subject: x\n");
  assert.match(header(3, 40), /^# V2c labels, batch 3: 40/);
  assert.match(header(3, 40), /keeps the program's behaviour and aims at clearer or simpler code/);
});

test("the audit check compares Aside's labels with V2's audit on audited items only", () => {
  const items = [{ item: "1", repo: "a/b", sha: "1", path: "x" }, { item: "2", repo: "a/b", sha: "2", path: "x" }, { item: "3", repo: "a/b", sha: "3", path: "x" }];
  const labels = new Map([["1", "Y"], ["2", "N"], ["3", "Y"]]);
  const audit = new Map([["a/b@1:x", "Y"], ["a/b@2:x", "Y"]]);
  assert.deepEqual(auditCheck(items, labels, audit), { n: 2, same: 1, share: 0.5 });
});

test("DT's Aside header adds the no-tools line and keeps V2b's question", () => {
  const h = header(2, 40, "dt");
  assert.match(h, /^# DT labels, batch 2: 40/);
  assert.match(h, /keeps the program's behaviour and aims at clearer or simpler code/);
  assert.match(h, /Answer from the text only; do not use tools or search\.\n$/);
});
