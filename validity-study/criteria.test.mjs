import assert from "node:assert/strict";
import { test } from "node:test";
import { resolveBlobs } from "./6-blobs.mjs";
import { priorActivity } from "./7-prior.mjs";
import { criteriaMarkdown, criterionEffects, toCriteriaFiles } from "./criteria-analysis.mjs";
import { CRITERIA, criteriaQuery, criteriaRows, joinFiles, newestJudgments } from "./criteria.mjs";
import { StudyError } from "./errors.mjs";

const SHA = "a".repeat(40);

test("the cache query takes only blob shas", () => {
  assert.match(criteriaQuery([{ blob: SHA }, { blob: SHA }]), new RegExp(`IN \\('${SHA}'\\);`));
  assert.throws(() => criteriaQuery([{ blob: "x'); DROP TABLE runs; --" }]), StudyError);
  assert.throws(() => criteriaQuery([]), StudyError);
});

test("the newest judgment per blob becomes one row per file", () => {
  const exported = [{ results: [
    { blob_sha: SHA, rubric_version: "old", created_at: "2026-01-01", criteria: '{"naming":2}', confidence: "{}" },
    { blob_sha: SHA, rubric_version: "2026-12-01", created_at: "2026-12-06", criteria: '{"naming":4,"error_handling":3}', confidence: '{"naming":0.4}' },
  ] }];
  const [row] = criteriaRows([{ repo: "a/b", path: "x.ts", blob: SHA }, { repo: "a/b", path: "y.ts", blob: "b".repeat(40) }], newestJudgments(exported));
  assert.equal(row.rubric, "2026-12-01");
  assert.equal(row.naming, 4);
  assert.equal(row.naming_conf, 0.4);
  assert.equal(row.types, "");
  assert.equal(Object.keys(row).length, 3 + CRITERIA.length * 2);
});

test("files join on repository and path", () => {
  const joined = joinFiles([{ repo: "a/b", path: "x", fixed: "1" }, { repo: "a/b", path: "y", fixed: "0" }], [{ repo: "a/b", path: "x", naming: "4" }], [{ repo: "a/b", path: "x", priorCommits: "3" }]);
  assert.deepEqual(joined, [{ repo: "a/b", path: "x", fixed: "1", naming: "4", priorCommits: "3" }]);
});

test("blobs come from the tree, or the contents API when the tree is truncated", async () => {
  const get = async (path) => (path.includes("/git/trees/") ? { truncated: true, tree: [{ path: "a.ts", type: "blob", sha: "1" }] } : { sha: "2" });
  const scores = [{ repo: "o/r", sha: "c", path: "a.ts" }, { repo: "o/r", sha: "c", path: "deep/b.ts" }];
  assert.deepEqual(await resolveBlobs(get, scores), [{ repo: "o/r", path: "a.ts", blob: "1" }, { repo: "o/r", path: "deep/b.ts", blob: "2" }]);
});

test("prior activity counts the commits before grading", async () => {
  const get = async (path) => (path.includes("page=1") ? [{}, {}] : []);
  assert.deepEqual(await priorActivity(get, [{ repo: "o/r", path: "a.ts" }], [{ repo: "o/r", branch: "main" }]), [{ repo: "o/r", path: "a.ts", priorCommits: 2 }]);
  await assert.rejects(priorActivity(get, [{ repo: "x/y", path: "a" }], []), StudyError);
});

/** Files where poor error handling (1–5) doubles the odds of a fix per point lost, laid out by
 *  frequency so the fitted odds ratio is known. */
function simulated() {
  const rows = [];
  let i = 0;
  for (const repo of ["o/a", "o/b"]) {
    for (let eh = 1; eh <= 5; eh++) {
      const p = 1 / (1 + Math.exp(-(1 - 0.693 * (eh - 1))));
      for (let k = 0; k < 100; k++, i++) {
        const row = { repo, path: `f${i}${i % 4 === 0 ? ".py" : ".ts"}`, fixed: k < Math.round(p * 100) ? 1 : 0, lines: 50 + (i % 7) * 30, commits: (i % 3) + 1, fixes: 0, priorCommits: i % 5 };
        CRITERIA.forEach((c, n) => {
          row[c] = c === "error_handling" ? eh : 1 + (Math.floor(i / (n + 1)) % 5);
          row[`${c}_conf`] = 0.8;
        });
        rows.push(row);
      }
    }
  }
  return rows;
}

test("the criterion that drives fixes stands out and the page reports it", () => {
  const effects = criterionEffects(toCriteriaFiles(simulated()));
  const errorHandling = effects.find((e) => e.criterion === "error_handling");
  assert.ok(errorHandling.main.or > 0.4 && errorHandling.main.or < 0.6, `or ${errorHandling.main.or}`);
  assert.ok(errorHandling.holmP < 0.001);
  const page = criteriaMarkdown(simulated(), { outcomes: 1000, criteria: 1000 });
  assert.match(page, /★ error_handling \| 1000 \| 0\.\d\d/);
  assert.match(page, /AUC 0\.\d{3} → 0\.\d{3}/);
});
