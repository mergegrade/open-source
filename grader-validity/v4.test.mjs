import assert from "node:assert/strict";
import { test } from "node:test";
import { parseReply, prompt, topLevel } from "./v4-classify.mjs";
import { eligibleFiles, humanComments, isBot, referenceCommit } from "./v4-mine.mjs";

test("isBot and humanComments drop bots and the author", () => {
  assert.equal(isBot({ login: "coderabbitai[bot]", type: "Bot" }), true);
  assert.equal(isBot({ login: "renovate", type: "User" }), true);
  const cs = [{ user: { login: "me", type: "User" } }, { user: { login: "rev", type: "User" } }, { user: { login: "x[bot]", type: "Bot" } }];
  assert.deepEqual(humanComments(cs, "me").map((c) => c.user.login), ["rev"]);
});

test("eligibleFiles needs two scored modified/added files and at most 30 files", () => {
  const f = (filename, status = "modified") => ({ filename, status });
  assert.equal(eligibleFiles([f("src/a.ts"), f("src/b.test.ts")]), null);
  assert.equal(eligibleFiles([f("src/a.ts"), f("src/b.ts", "removed")]), null);
  assert.equal(eligibleFiles([f("src/a.ts"), f("lib/b.py", "added"), f("README.md")]).length, 2);
  assert.equal(eligibleFiles(Array.from({ length: 31 }, (_, i) => f(`src/f${i}.ts`))), null);
});

test("referenceCommit takes the earliest comment's original commit", () => {
  assert.equal(referenceCommit([{ created_at: "2026-02-02", original_commit_id: "b" }, { created_at: "2026-01-01", original_commit_id: "a" }]), "a");
});

test("parseReply reads id/label lines and ignores others", () => {
  assert.deepEqual(parseReply("12 M\n`13 O`\n99 M\nnoise", [12, 13]), { 12: "M", 13: "O" });
  assert.deepEqual(parseReply("**14**: m", [14]), { 14: "M" });
});

test("prompt lists every comment and topLevel drops replies", () => {
  const p = prompt([{ id: 5, path: "a.ts", hunk: "@@", body: "rename this" }]);
  assert.match(p, /### Comment 5/);
  assert.deepEqual(topLevel([{ reply: 0 }, { reply: 1 }]).length, 1);
});

test("firstPerRepo keeps the first rows of each repository", async () => {
  const { firstPerRepo } = await import("./v4-trim.mjs");
  const out = firstPerRepo(["h", "a/b,1", "a/b,2", "c/d,1", "a/b,3"], 2);
  assert.deepEqual(out, ["h", "a/b,1", "a/b,2", "c/d,1"]);
});
