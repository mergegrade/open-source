import { test } from "node:test";
import assert from "node:assert/strict";
import { e3Markdown, prLabel, toStudyPrs, untestedEffect, verdictsByPr } from "./e3.mjs";

const verdicts = verdictsByPr([
  { repo: "a/b", pr: "1", verdict: "not" },
  { repo: "a/b", pr: "1", verdict: "bug" },
  { repo: "a/b", pr: "2", verdict: "not" },
]);

test("labels: any real defect is a bug, no candidate is clean, only non-defects is left out", () => {
  assert.equal(prLabel({ repo: "a/b", pr: "1", candidates: "2" }, verdicts), "bug");
  assert.equal(prLabel({ repo: "a/b", pr: "2", candidates: "1" }, verdicts), null);
  assert.equal(prLabel({ repo: "a/b", pr: "3", candidates: "0" }, verdicts), "clean");
});

test("pull requests without a logic change are left out", () => {
  const rows = [
    { repo: "a/b", pr: "3", candidates: "0", logicFiles: "0", untested: "0", changed: "5", files: "1", insider: "1" },
    { repo: "a/b", pr: "4", candidates: "0", logicFiles: "2", untested: "1", changed: "9", files: "2", insider: "0" },
  ];
  assert.deepEqual(toStudyPrs(rows, []).map((p) => p.untested), [1]);
});

test("the effect recovers a planted odds ratio and the report states the reading", () => {
  const prs = [];
  for (let i = 0; i < 2000; i++) {
    const untested = i % 2;
    const size = (i % 7) / 2;
    const p = 1 / (1 + Math.exp(-(-1.5 + Math.log(2) * untested + 0.2 * size)));
    prs.push({ repo: i % 3 ? "x/y" : "z/w", bug: (i * 0.618) % 1 < p ? 1 : 0, untested, logChanged: size, logFiles: (i % 5) / 3, insider: i % 4 === 0 ? 1 : 0 });
  }
  const e = untestedEffect(prs);
  assert.ok(e.or > 1.5 && e.or < 2.7, String(e.or));
  assert.match(e3Markdown(prs), /Preregistered reading: supported/);
});
