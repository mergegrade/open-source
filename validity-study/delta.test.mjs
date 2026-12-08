import assert from "node:assert/strict";
import { test } from "node:test";
import { collectDeltas, scoreClient } from "./14-deltas.mjs";
import { changedFiles, deltaMarkdown, firstChanges, toDeltaFiles, windowAround } from "./delta.mjs";

test("windows run 90 days either side of the merge, excluding the merge second", () => {
  assert.deepEqual(windowAround("2026-06-10T00:00:00Z", "after"), { since: "2026-06-10T00:00:01.000Z", until: "2026-09-08T00:00:00.000Z" });
  assert.deepEqual(windowAround("2026-06-10T00:00:00Z", "before"), { since: "2026-03-12T00:00:00.000Z", until: "2026-06-09T23:59:59.000Z" });
  assert.throws(() => windowAround("soon", "after"));
});

test("only graded code files changed in place count", () => {
  const files = [
    { filename: "a.ts", status: "modified" },
    { filename: "b.ts", status: "renamed" },
    { filename: "c.md", status: "modified" },
    { filename: "d.py", status: "modified" },
  ];
  assert.deepEqual(changedFiles(files, new Set(["a.ts", "b.ts", "c.md"])).map((f) => f.filename), ["a.ts"]);
});

test("each file keeps its earliest merged pull request", () => {
  const rows = firstChanges([
    { repo: "o/r", path: "a.ts", mergedAt: "2026-07-01T00:00:00Z", number: 2 },
    { repo: "o/r", path: "a.ts", mergedAt: "2026-06-05T00:00:00Z", number: 1 },
    { repo: "o/r", path: "b.ts", mergedAt: "2026-06-20T00:00:00Z", number: 2 },
  ]);
  assert.deepEqual(rows.map((r) => `${r.path}#${r.number}`), ["a.ts#1", "b.ts#2"]);
});

function fakeGitHub() {
  const source = (text) => ({ encoding: "base64", content: Buffer.from(text).toString("base64") });
  const routes = [
    [/\/pulls\/7$/, { merged_at: "2026-06-10T00:00:00Z", merge_commit_sha: "m7", base: { ref: "main" } }],
    [/\/commits\/m7$/, { parents: [{ sha: "p7" }] }],
    [/\/pulls\/7\/files/, [{ filename: "a.ts", status: "modified", sha: "after1", additions: 5, deletions: 3 }]],
    [/\/contents\/a\.ts\?ref=p7$/, source("old")],
    [/\/git\/blobs\/after1$/, source("new")],
    [/commits\?.*since=2026-06-10/, [{ commit: { message: "fix: crash" } }, { commit: { message: "tidy" } }]],
    [/commits\?.*until=2026-06-09/, [{ commit: { message: "feat" } }]],
  ];
  const calls = [];
  const get = async (path) => {
    calls.push(path);
    const hit = routes.find(([re]) => re.test(path));
    if (!hit) throw new Error(`unexpected ${path}`);
    return hit[1];
  };
  return { get, calls };
}

test("a pull request becomes one row per file, and finished work is not fetched again", async () => {
  const { get, calls } = fakeGitHub();
  const score = async (_path, source) => ({ score: source === "old" ? 80 : 71.5, lines: 40 });
  const saved = [];
  const prs = [{ repo: "o/r", number: "7", bot: "0", touched: "a.ts" }, { repo: "o/r", number: "8", bot: "1", touched: "a.ts" }];
  const branches = new Map([["o/r", "main"]]);
  const rows = await collectDeltas(get, score, prs, branches, (e) => saved.push(e));
  assert.deepEqual(rows, [{ repo: "o/r", path: "a.ts", number: "7", mergedAt: "2026-06-10T00:00:00Z", before: 80, after: 71.5, linesAfter: 40, additions: 5, deletions: 3, commits: 2, fixes: 1, priorCommits: 1 }]);
  assert.equal(saved.length, 2);

  const done = { prs: new Map([[saved[0].pr, saved[0].changes]]), rows: new Map([["o/r\u0000a.ts", saved[1].row]]) };
  const before = calls.length;
  assert.deepEqual(await collectDeltas(get, score, prs, branches, () => {}, done), rows);
  assert.equal(calls.length, before);
  assert.deepEqual(await collectDeltas(get, score, prs, new Map([["o/r", "v8"]]), () => {}, done), []);
});

test("the scorer reads scored and unscored answers and rejects other statuses", async () => {
  const answer = (status, body) => async () => ({ status, json: async () => body });
  assert.deepEqual(await scoreClient("u", "t", answer(200, { result: { status: "scored", score: 77, lines: 12 } }))("a.ts", "x"), { score: 77, lines: 12 });
  assert.deepEqual(await scoreClient("u", "t", answer(200, { result: { status: "unscored", lines: 9000 } }))("a.ts", "x"), { score: "", lines: 9000 });
  assert.deepEqual(await scoreClient("u", "t", answer(413, {}))("a.ts", "x"), { score: "", lines: "" });
  await assert.rejects(scoreClient("u", "t", answer(500, {}))("a.ts", "x"));
  assert.throws(() => scoreClient("u", ""));
});

test("the page reports raw rates and every pre-named test", () => {
  const rows = [];
  for (let i = 0; i < 400; i++) {
    const delta = (i % 9) - 4;
    rows.push({ repo: i % 2 ? "o/a" : "o/b", before: String(60 + (i % 30)), after: String(60 + (i % 30) + delta), fixes: String((delta < -2 && i % 3 === 0) || i % 5 === 0 ? 1 : 0), linesAfter: String(50 + (i % 13) * 20), additions: String(i % 17), deletions: String(i % 5), priorCommits: String(i % 4) });
  }
  rows.push({ repo: "o/a", before: "", after: "70", fixes: "0", linesAfter: "1", additions: "1", deletions: "0", priorCommits: "0" });
  const files = toDeltaFiles(rows);
  assert.equal(files.length, 400);
  const page = deltaMarkdown(files);
  assert.match(page, /Raw fix rates: dropped ≥2 points/);
  assert.match(page, /\| ★ Score change, per −10 points \| 400 \|/);
  assert.match(page, /Dropped ≥2 vs rose ≥2 points \| 267 \|/);
});
