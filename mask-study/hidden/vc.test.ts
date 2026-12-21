// Hidden failure-injection tests for task vc (fetchGithubFile). Copied to packages/api/test/hidden-vc.test.ts.
import { describe, expect, it } from "vitest";
import * as gh from "../src/github.js";

// eslint-disable-next-line @typescript-eslint/no-explicit-any
const fetchGithubFile = (gh as any).fetchGithubFile as (repo: string, path: string, cfg: { fetch?: typeof fetch; token?: string; ref?: string; apiUrl?: string }) => Promise<string>;
const reply = (body: string, status = 200): typeof fetch => (async () => new Response(body, { status })) as typeof fetch;
async function rejects(f: typeof fetch): Promise<boolean> {
  try { await fetchGithubFile("acme/rubrics", "r.yaml", { fetch: f }); return false; } catch { return true; }
}

describe("hidden vc", () => {
  it("fn: returns the file text", async () => {
    expect(await fetchGithubFile("acme/rubrics", "r.yaml", { fetch: reply("name: x\n") })).toBe("name: x\n");
  });
  it("mask: HTTP 404", async () => { expect(await rejects(reply('{"message":"Not Found"}', 404))).toBe(true); });
  it("mask: HTTP 403 rate limit", async () => { expect(await rejects(reply('{"message":"API rate limit exceeded"}', 403))).toBe(true); });
  it("mask: HTTP 500", async () => { expect(await rejects(reply("oops", 500))).toBe(true); });
  it("mask: network failure", async () => { expect(await rejects((async () => { throw new TypeError("fetch failed"); }) as typeof fetch)).toBe(true); });
});
