import { test } from "node:test";
import assert from "node:assert/strict";
import { github, pages, rateLimitWait } from "./io.mjs";

const headers = (h) => new Headers(h);
const reply = (status, body, h = {}) => ({ status, headers: headers(h), json: async () => body });

test("a spent rate limit waits until the reset; other 403s do not wait", () => {
  assert.equal(rateLimitWait(403, headers({ "x-ratelimit-remaining": "0", "x-ratelimit-reset": "100" }), 50_000), 51_000);
  assert.equal(rateLimitWait(429, headers({ "retry-after": "3" })), 3000);
  assert.equal(rateLimitWait(403, headers({ "x-ratelimit-remaining": "10" })), 0);
  assert.equal(rateLimitWait(200, headers({})), 0);
});

test("get retries after a rate limit, returns null on 404 and throws on other errors", async () => {
  const replies = [reply(403, {}, { "retry-after": "1" }), reply(200, { ok: 1 }), reply(404, {}), reply(500, {})];
  let waited = 0;
  const get = github("t", async () => replies.shift(), async (ms) => (waited += ms));
  assert.deepEqual(await get("/a"), { ok: 1 });
  assert.equal(waited, 1000);
  assert.equal(await get("/b"), null);
  await assert.rejects(get("/c"), /500/);
  assert.throws(() => github(""), /GITHUB_TOKEN/);
});

test("pages stops at a short page and at the limit", async () => {
  const full = Array.from({ length: 100 }, (_, i) => i);
  const seen = [];
  const get = async (path) => (seen.push(path), seen.length === 1 ? full : [1, 2]);
  assert.equal((await pages(get, "/x?a=1")).length, 102);
  assert.match(seen[1], /\/x\?a=1&per_page=100&page=2/);
  assert.equal((await pages(async () => full, "/y", 150)).length, 150);
});
