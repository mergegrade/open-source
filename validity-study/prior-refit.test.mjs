import assert from "node:assert/strict";
import { test } from "node:test";
import { StudyError } from "./errors.mjs";
import { priorMarkdown, priorRefit, toPriorFiles } from "./prior-refit.mjs";

const outcome = (path, score, lines, commits, fixes) => ({ repo: "a/b", path, score: String(score), lines: String(lines), commits: String(commits), fixes: String(fixes), fixed: fixes > 0 ? "1" : "0" });

test("toPriorFiles joins prior commits and keeps other commits apart from fixes", () => {
  const [file] = toPriorFiles([outcome("x.ts", 70, 100, 3, 1)], [{ repo: "a/b", path: "x.ts", priorCommits: "4" }]);
  assert.equal(file.logPrior, Math.log1p(4));
  assert.equal(file.logOther, Math.log1p(2));
  assert.equal(file.fixed, 1);
});

test("toPriorFiles refuses a file without prior activity", () => {
  assert.throws(() => toPriorFiles([outcome("x.ts", 70, 100, 0, 0)], []), StudyError);
});

test("priorRefit reports an odds ratio near 1 when the score adds nothing to prior activity", () => {
  const outcomes = [];
  const prior = [];
  for (let i = 0; i < 400; i++) {
    const busy = i % 2;
    const fixes = busy && i % 8 !== 1 ? 1 : i % 16 === 0 ? 1 : 0;
    outcomes.push({ ...outcome(`f${i}.ts`, 50 + ((i * 37) % 40), 20 + ((i * 13) % 300), fixes + (i % 3), fixes), repo: i % 4 ? "a/b" : "c/d" });
    prior.push({ repo: i % 4 ? "a/b" : "c/d", path: `f${i}.ts`, priorCommits: String(busy * 5) });
  }
  const result = priorRefit(toPriorFiles(outcomes, prior));
  assert.equal(result.n, 400);
  assert.ok(Math.abs(result.priorWindow.coef) < 0.5);
  assert.ok(result.auc.sizePrior > result.auc.repository);
  assert.match(priorMarkdown(result), /before\*\* grading/);
});
