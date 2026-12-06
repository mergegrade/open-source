import assert from "node:assert/strict";
import { test } from "node:test";
import { collectPullRequests } from "./10-prs.mjs";
import { costEffects, costMarkdown, ols, prRow, toPullRequests } from "./cost.mjs";

test("OLS recovers a known line", () => {
  const [intercept, slope] = ols([[0], [1], [2], [3]], [1, 3, 5, 7.0000001]);
  assert.ok(Math.abs(intercept.coef - 1) < 1e-6 && Math.abs(slope.coef - 2) < 1e-6);
});

test("a pull request row keeps cost signals and marks insiders and bots", () => {
  const pr = { number: 7, created_at: "2026-06-02T00:00:00Z", merged_at: "2026-06-03T12:00:00Z", additions: 10, deletions: 5, changed_files: 2, commits: 3, review_comments: 4, comments: 1, author_association: "MEMBER", user: { type: "User" } };
  assert.deepEqual(prRow("o/r", pr, new Set(["b.ts", "a.ts"])), { repo: "o/r", number: 7, hours: 36, changed: 15, files: 2, commits: 3, reviewComments: 4, comments: 1, insider: 1, bot: 0, touched: "a.ts b.ts" });
});

test("pull requests take the lowest touched score and drop bots", () => {
  const scores = [{ repo: "o/r", path: "a.ts", score: "80", lines: "100" }, { repo: "o/r", path: "b.ts", score: "60", lines: "10" }];
  const prs = toPullRequests([{ repo: "o/r", touched: "a.ts b.ts", bot: 0, changed: 15, files: 2, insider: 1, hours: 36, reviewComments: 4, comments: 1, commits: 3 }, { repo: "o/r", touched: "a.ts", bot: 1 }, { repo: "o/r", touched: "zz.ts", bot: 0 }], scores);
  assert.equal(prs.length, 1);
  assert.equal(prs[0].minScore, 60);
  assert.ok(Math.abs(prs[0].logFileLines - (Math.log(100) + Math.log(10)) / 2) < 1e-12);
});

test("collection follows commits to their merged pull requests once each", async () => {
  const calls = [];
  const get = async (path) => {
    calls.push(path);
    if (path.includes("/commits?")) return path.includes("page=1") ? [{ sha: "s1" }] : [];
    if (path.endsWith("/pulls")) return [{ number: 9, merged_at: "2026-06-05T00:00:00Z" }, { number: 10, merged_at: null }];
    return { number: 9, created_at: "2026-06-04T00:00:00Z", merged_at: "2026-06-05T00:00:00Z", additions: 1, deletions: 1, changed_files: 1, commits: 1, review_comments: 0, comments: 0, author_association: "NONE", user: { type: "User" } };
  };
  const rows = await collectPullRequests(get, [{ repo: "o/r", path: "a.ts" }, { repo: "o/r", path: "b.ts" }], [{ repo: "o/r", branch: "main" }]);
  assert.equal(rows.length, 1);
  assert.equal(rows[0].touched, "a.ts b.ts");
  assert.equal(calls.filter((c) => c.endsWith("/pulls")).length, 1);
});

test("a known cost effect is recovered and reported", () => {
  const prs = [];
  for (let i = 0; i < 400; i++) {
    const minScore = 50 + (i % 41);
    const logChanged = Math.log1p(10 + (i % 13) * 7);
    prs.push({ repo: i % 2 ? "o/a" : "o/b", minScore, logFileLines: Math.log(50 + (i % 17) * 20), logChanged, logFiles: Math.log1p(1 + (i % 5)), insider: i % 3 ? 1 : 0, logHours: 3 - 0.2 * (minScore / 10) + 0.3 * logChanged + ((i * 7) % 11) / 50, logDiscussion: 1, logCommits: (i % 4) / 3 });
  }
  const [hours] = costEffects(prs);
  assert.ok(Math.abs(hours.ratio - Math.exp(-0.2)) < 0.02, `ratio ${hours.ratio}`);
  assert.match(costMarkdown(prs), /★ Hours from opening to merge \| 400 \| 0\.8\d/);
});
