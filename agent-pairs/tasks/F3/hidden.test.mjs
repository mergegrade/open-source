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

describe("x1 hidden F3", () => {
  it("drops withdrawn advisories and merges aliases", async () => {
    const dir = await npmRepo({ a: "1.0.0", b: "1.0.0" });
    const osv = fakeOsv(
      { "npm:a": ["GHSA-1", "PYSEC-1", "GONE", "SOLO"], "npm:b": ["CVE-1", "GHSA-2", "GHSA-3"] },
      {
        "GHSA-1": { ...sev("LOW"), aliases: ["CVE-1"] },
        "PYSEC-1": { aliases: ["GHSA-1"] }, // moderate; chain PYSEC-1 -> GHSA-1 -> CVE-1
        "CVE-1": sev("HIGH"),
        GONE: { ...sev("CRITICAL"), withdrawn: "2026-01-01T00:00:00Z" },
        SOLO: sev("CRITICAL"),
        "GHSA-2": { ...sev("LOW"), aliases: ["NOT-FOUND-HERE"] },
        "GHSA-3": { ...sev("MODERATE"), aliases: ["GHSA-2"], withdrawn: "" }, // empty: not withdrawn
      },
    );
    const r = /** @type {any} */ (await auditDependencies(dir, null, osv.fetcher));
    assert.equal(r.advisories, 3);
    assert.deepEqual({ critical: r.critical, high: r.high, moderate: r.moderate, low: r.low }, { critical: 1, high: 1, moderate: 1, low: 0 });
    assert.equal(r.withdrawn, 1);
    assert.equal(r.duplicates, 3);
  });
  it("reports zeros when nothing is withdrawn or aliased", async () => {
    const dir = await npmRepo({ a: "1.0.0" });
    const r = /** @type {any} */ (await auditDependencies(dir, null, fakeOsv({ "npm:a": ["X", "Y"] }, { X: sev("HIGH"), Y: 500 }).fetcher));
    assert.deepEqual([r.advisories, r.high, r.moderate, r.withdrawn, r.duplicates], [2, 1, 1, 0, 0]);
  });
});
