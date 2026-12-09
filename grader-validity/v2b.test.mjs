import assert from "node:assert/strict";
import { test } from "node:test";
import { cut, items } from "./v2b-label.mjs";
import { consistency, keep, readLabels } from "./v2b-sample.mjs";

const row = (repo, sha, path, group = "refactor") => ({ repo, sha, parent: "p", path, group, subject: "refactor x", linesBefore: "100", linesAfter: "100", added: "10", deleted: "10" });

test("items numbers every refactor candidate once and marks audited ones", () => {
  const c = [row("a/b", "1", "x.ts"), row("a/b", "2", "y.ts"), row("a/b", "3", "z.ts", "control")];
  const out = items(c, [{ repo: "a/b", sha: "2", path: "y.ts" }]);
  assert.equal(out.length, 2);
  assert.deepEqual(out.map((it) => it.item), ["1", "2"]);
  assert.equal(out.find((it) => it.sha === "2").audited, "1");
  assert.equal(out.find((it) => it.sha === "1").audited, "0");
});

test("cut keeps short diffs and marks long ones", () => {
  assert.equal(cut("a\nb\n"), "a\nb");
  const long = Array.from({ length: 200 }, (_, i) => String(i)).join("\n");
  assert.match(cut(long), /\(diff cut at 160 lines\)$/);
  assert.equal(cut(long).split("\n").length, 161);
});

test("readLabels accepts Y/N only", () => {
  assert.equal(readLabels([{ item: "1", label: " y " }]).get("1"), "Y");
  assert.throws(() => readLabels([{ item: "2", label: "maybe" }]));
});

test("keep drops N and, for the primary, V2-audited Y", () => {
  const c = [row("a/b", "1", "x.ts"), row("a/b", "2", "y.ts"), row("a/b", "3", "z.ts"), row("a/b", "4", "w.ts", "control")];
  const its = [
    { item: "1", audited: "0", repo: "a/b", sha: "1", path: "x.ts" },
    { item: "2", audited: "1", repo: "a/b", sha: "2", path: "y.ts" },
    { item: "3", audited: "0", repo: "a/b", sha: "3", path: "z.ts" },
  ];
  const labels = new Map([["1", "Y"], ["2", "Y"], ["3", "N"]]);
  assert.deepEqual(keep(c, its, labels, false).map((r) => r.sha), ["1", "4"]);
  assert.deepEqual(keep(c, its, labels, true).map((r) => r.sha), ["1", "2", "4"]);
});

test("consistency compares only audited items", () => {
  const its = [{ item: "1", repo: "a", sha: "1", path: "x" }, { item: "2", repo: "a", sha: "2", path: "y" }, { item: "3", repo: "a", sha: "3", path: "z" }];
  const audit = [{ repo: "a", sha: "1", path: "x", label: "Y" }, { repo: "a", sha: "2", path: "y", label: "N" }];
  const c = consistency(its, new Map([["1", "Y"], ["2", "Y"], ["3", "N"]]), audit);
  assert.deepEqual([c.n, c.same], [2, 1]);
});
