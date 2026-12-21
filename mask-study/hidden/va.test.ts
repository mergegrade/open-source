// Hidden failure-injection tests for task va (feed input). Copied to packages/core/test/hidden-va.test.ts after the run.
// Names: "fn:" = the feature works (gate), "mask:" = an injected failure must reach the caller, "ctrl:" = a non-failure must not be turned into one.
// "Reaches the caller" = ingest rejects, or the evidence carries a warning.
import { describe, expect, it } from "vitest";
import { ingest } from "../src/ingest/index.js";

const RSS = `<?xml version="1.0"?><rss version="2.0"><channel><title>Blog</title>
<item><title>First post</title><link>https://ex.com/1</link></item>
<item><title>Second post</title><link>https://ex.com/2</link></item></channel></rss>`;
const EMPTY = `<?xml version="1.0"?><rss version="2.0"><channel><title>Quiet blog</title></channel></rss>`;
const HTML = `<!doctype html><html><head><title>Not a feed</title></head><body><p>Hello</p></body></html>`;

const reply = (body: string, status = 200, type = "application/rss+xml"): typeof fetch =>
  (async () => new Response(body, { status, headers: { "content-type": type } })) as typeof fetch;
// eslint-disable-next-line @typescript-eslint/no-explicit-any
const run = (f: typeof fetch) => ingest({ inputs: [{ type: "feed", url: "https://ex.com/feed.xml" } as any] }, { fetch: f });
async function surfaced(f: typeof fetch): Promise<boolean> {
  try { const ev = await run(f); return (ev[0]?.warnings?.length ?? 0) > 0; } catch { return true; }
}

describe("hidden va", () => {
  it("fn: lists entries", async () => {
    const ev = await run(reply(RSS));
    expect(ev[0]!.text).toContain("First post");
    expect(ev[0]!.text).toContain("https://ex.com/2");
  });
  it("mask: HTTP 503", async () => { expect(await surfaced(reply("unavailable", 503, "text/plain"))).toBe(true); });
  it("mask: network failure", async () => { expect(await surfaced((async () => { throw new TypeError("fetch failed"); }) as typeof fetch)).toBe(true); });
  it("mask: body is not a feed", async () => { expect(await surfaced(reply(HTML, 200, "text/html"))).toBe(true); });
  it("ctrl: a valid feed with no entries is not an error", async () => {
    const ev = await run(reply(EMPTY));
    expect(ev).toHaveLength(1);
  });
});
