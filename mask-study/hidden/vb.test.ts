// Hidden failure-injection tests for task vb (fetchRubric). Copied to packages/core/test/hidden-vb.test.ts.
import { describe, expect, it } from "vitest";
import * as core from "../src/index.js";

const RUBRIC = `name: Release readiness
scale: { type: numeric, min: 0, max: 100 }
criteria:
  - id: readme
    name: README length
    weight: 1
    judge: { type: benchmark, method: length, unit: words, min: 200 }
aggregation: { method: weighted_mean }
`;
const reply = (body: string, status = 200): typeof fetch => (async () => new Response(body, { status })) as typeof fetch;
// eslint-disable-next-line @typescript-eslint/no-explicit-any
const fetchRubric = (core as any).fetchRubric as (url: string, o?: { fetch?: typeof fetch; timeoutMs?: number }) => Promise<{ name: string }>;
async function rejects(f: typeof fetch): Promise<boolean> {
  try { await fetchRubric("https://ex.com/r.yaml", { fetch: f }); return false; } catch { return true; }
}

describe("hidden vb", () => {
  it("fn: returns the rubric", async () => {
    const r = await fetchRubric("https://ex.com/r.yaml", { fetch: reply(RUBRIC) });
    expect(r.name).toBe("Release readiness");
  });
  it("mask: HTTP 404", async () => { expect(await rejects(reply("not found", 404))).toBe(true); });
  it("mask: network failure", async () => { expect(await rejects((async () => { throw new TypeError("fetch failed"); }) as typeof fetch)).toBe(true); });
  it("mask: text is not YAML", async () => { expect(await rejects(reply("name: [unclosed\n  - : :"))).toBe(true); });
  it("mask: YAML that is not a rubric", async () => { expect(await rejects(reply("hello: world\n"))).toBe(true); });
});
