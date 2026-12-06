// node --test   (from this folder): the study's pure parts and each step against fakes.
import assert from "node:assert/strict";
import { test } from "node:test";
import { resolveCommits } from "./1-resolve-commits.mjs";
import { requestGrades } from "./2-grade.mjs";
import { outcomes } from "./4-outcomes.mjs";
import { quartileGroups, resultsMarkdown, toFiles } from "./analysis.mjs";
import { formatCsv, parseCsv } from "./csv.mjs";
import { StudyError } from "./errors.mjs";
import { allPages, githubClient } from "./github.mjs";
import { outcomeOf, parseRepoList, scoredRows, windowQuery } from "./study.mjs";

test("CSV round-trips quoted fields and refuses nothing to write", () => {
  const rows = [{ path: 'src/a,b.ts', note: 'say "hi"', n: 3 }];
  assert.deepEqual(parseCsv(formatCsv(rows)), [{ path: "src/a,b.ts", note: 'say "hi"', n: "3" }]);
  assert.throws(() => formatCsv([]), StudyError);
  assert.throws(() => parseCsv(""), StudyError);
});

test("the repository list skips comments and blank lines", () => {
  assert.deepEqual(parseRepoList("# header\nacme/a\n\n  acme/b  \n"), ["acme/a", "acme/b"]);
});

test("a file's outcome counts fix commits by message", () => {
  const file = { repo: "acme/a", path: "x.ts" };
  assert.deepEqual(outcomeOf(file, ["Fix crash on empty input", "docs: typo", "Revert \"add cache\"", "prefix handling"]), { ...file, commits: 4, fixes: 2, fixed: 1 });
  assert.equal(outcomeOf(file, []).fixed, 0);
  assert.match(windowQuery("main", "src/a b.ts"), /path=src%2Fa%20b\.ts&since=2026-06-01/);
});

test("the D1 export keeps scored rows only", () => {
  const exported = [{ results: [{ repo: "a/b", sha: "s", path: "x.ts", score: 70, lines: 10, extra: 1 }, { repo: "a/b", sha: "s", path: "y.ts", score: null, lines: 5 }] }];
  assert.deepEqual(scoredRows(exported), [{ repo: "a/b", sha: "s", path: "x.ts", score: 70, lines: 10 }]);
  assert.deepEqual(scoredRows({}), []);
  assert.deepEqual(scoredRows(exported, [{ repo: "old/name", sha: "s" }])[0].repo, "old/name");
});

const fakeFetch = (routes) => async (url) => {
  const hit = routes.find(([prefix]) => url.includes(prefix));
  return hit ? { status: 200, json: async () => hit[1], text: async () => JSON.stringify(hit[1]) } : { status: 404, json: async () => ({}), text: async () => "not found" };
};

test("the GitHub client needs a token, pages until a short page, and names failures", async () => {
  assert.throws(() => githubClient(""), StudyError);
  const pages = [Array.from({ length: 2 }, (_, i) => i), [2]];
  const get = async (path) => pages[Number(path.match(/page=(\d+)$/)[1]) - 1];
  assert.deepEqual(await allPages(get, "/x?y=1", 2), [0, 1, 2]);
  await assert.rejects(githubClient("t", fakeFetch([]))("/missing"), /GitHub: 404/);
});

test("steps 1, 2 and 4 against fakes", async () => {
  const get = githubClient("t", fakeFetch([["/commits?sha=trunk&until", [{ sha: "abc", commit: { committer: { date: "2026-05-31" } } }]], ["/repos/acme/a", { default_branch: "trunk" }]]));
  assert.deepEqual(await resolveCommits(get, ["acme/a"]), [{ repo: "acme/a", branch: "trunk", sha: "abc", committed: "2026-05-31" }]);

  const graded = await requestGrades([{ repo: "acme/a", sha: "abc" }], { origin: "https://m.test", token: "op", fetcher: fakeFetch([["/internal/public-grade", { kind: "grade" }]]) });
  assert.equal(graded[0].repo, "acme/a");
  await assert.rejects(requestGrades([{ repo: "acme/a", sha: "abc" }], { origin: "https://m.test", token: "op", fetcher: fakeFetch([]) }), /404 for acme\/a/);
  await assert.rejects(requestGrades([], { origin: "https://m.test", token: "" }), StudyError);

  const touched = githubClient("t", fakeFetch([["/repos/acme/a/commits?sha=trunk&path=x.ts", [{ commit: { message: "fix: x" } }, { commit: { message: "feat: y" } }]]]));
  assert.deepEqual(await outcomes(touched, [{ repo: "acme/a", path: "x.ts" }], [{ repo: "acme/a", branch: "trunk" }]), [{ repo: "acme/a", path: "x.ts", commits: 2, fixes: 1, fixed: 1 }]);
  await assert.rejects(outcomes(touched, [{ repo: "acme/z", path: "x.ts" }], []), /run step 1 again/);
});

test("analysis: quartiles and the results page", () => {
  const rows = [];
  for (let i = 0; i < 400; i++) {
    const score = 40 + (i % 50);
    // Lower scores get a fix more often; two repositories so the fixed effect has a column.
    rows.push({ repo: i % 2 ? "a/x" : "a/y", score: String(score), lines: String(100 + i), commits: String(3 + (i % 4)), fixes: String(score < 60 || i % 7 === 0 ? 1 : 0), fixed: String(score < 60 || i % 7 === 0 ? 1 : 0) });
  }
  const groups = quartileGroups(toFiles(rows));
  assert.equal(groups.reduce((n, g) => n + g.n, 0), 400);
  assert.ok(groups[0].events / groups[0].n > groups[3].events / groups[3].n);
  const page = resultsMarkdown(rows);
  assert.match(page, /Relative risk, lowest vs highest quartile: \*\*\d/);
  assert.match(page, /per 10 points of score: 0\.\d+/);
});
