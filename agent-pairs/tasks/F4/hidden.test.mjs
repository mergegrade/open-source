import assert from "node:assert/strict";
import { mkdtemp, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { describe, it } from "node:test";
import { auditDependencies } from "../src/osv.mjs";

/** A directory with a package.json declaring `pkgs` and a v3 package-lock.json locking them. */
async function npmRepo(/** @type {Record<string, string>} */ pkgs) {
  const dir = await mkdtemp(join(tmpdir(), "x1-osv-"));
  await writeFile(join(dir, "package.json"), JSON.stringify({ dependencies: Object.fromEntries(Object.keys(pkgs).map((n) => [n, "*"])) }));
  /** @type {Record<string, object>} */
  const packages = { "": {} };
  for (const [n, v] of Object.entries(pkgs)) packages[`node_modules/${n}`] = { version: v };
  await writeFile(join(dir, "package-lock.json"), JSON.stringify({ lockfileVersion: 3, packages }));
  return dir;
}

/** A stand-in for OSV: advisory ids per "ecosystem:name", details per id (a status number for
 *  an HTTP error), and a log of the URLs asked for. */
function fakeOsv(/** @type {Record<string, string[]>} */ vulns, /** @type {Record<string, object | number>} */ details = {}) {
  /** @type {string[]} */
  const asked = [];
  const fetcher = async (/** @type {string} */ url, /** @type {any} */ init) => {
    asked.push(url);
    if (url.endsWith("/querybatch")) {
      const { queries } = JSON.parse(init.body);
      return Response.json({ results: queries.map((/** @type {any} */ q) => ({ vulns: (vulns[`${q.package.ecosystem}:${q.package.name}`] ?? []).map((id) => ({ id })) })) });
    }
    const id = decodeURIComponent(url.split("/vulns/")[1]);
    const d = details[id];
    if (typeof d === "number") return new Response("", { status: d });
    return Response.json({ id, ...(d ?? {}) });
  };
  return { fetcher: /** @type {typeof fetch} */ (/** @type {unknown} */ (fetcher)), asked };
}
const sev = (/** @type {string} */ s) => ({ database_specific: { severity: s } });

describe("x1 hidden F4", () => {
  it("reports both caps and counts undetailed advisories as moderate", async () => {
    /** @type {Record<string, string>} */
    const pkgs = {};
    for (let i = 0; i < 5003; i++) pkgs[`p${i}`] = "1.0.0";
    const dir = await npmRepo(pkgs);
    const ids = Array.from({ length: 305 }, (_, i) => `ADV-${i}`);
    /** @type {Record<string, object>} */
    const details = Object.fromEntries(ids.map((id) => [id, sev("LOW")]));
    const osv = fakeOsv({ "npm:p0": ids }, details);
    const r = /** @type {any} */ (await auditDependencies(dir, null, osv.fetcher));
    assert.equal(r.packages, 5000);
    assert.equal(r.advisories, 305);
    assert.deepEqual(r.truncated, { packages: 3, advisories: 5 });
    assert.deepEqual({ critical: r.critical, high: r.high, moderate: r.moderate, low: r.low }, { critical: 0, high: 0, moderate: 5, low: 300 });
    assert.equal(osv.asked.filter((u) => u.includes("/vulns/")).length, 300);
  });
  it("reports nothing cut for a small audit", async () => {
    const dir = await npmRepo({ a: "1.0.0", b: "2.0.0" });
    const r = /** @type {any} */ (await auditDependencies(dir, null, fakeOsv({ "npm:a": ["X"] }, { X: sev("HIGH") }).fetcher));
    assert.deepEqual(r.truncated, { packages: 0, advisories: 0 });
    assert.equal(r.high, 1);
  });
});
