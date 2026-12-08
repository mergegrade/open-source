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

import { advisoryDetail, DetailUnavailable } from "../src/osv.mjs";

/** Details answers per id, consumed in order: a number is an HTTP status, "throw" a network error. */
function scripted(/** @type {Record<string, string[]>} */ vulns, /** @type {Record<string, (number | string | object)[]>} */ answers) {
  /** @type {string[]} */
  const asked = [];
  const fetcher = async (/** @type {string} */ url, /** @type {any} */ init) => {
    if (url.endsWith("/querybatch")) {
      const { queries } = JSON.parse(init.body);
      return Response.json({ results: queries.map((/** @type {any} */ q) => ({ vulns: (vulns[`${q.package.ecosystem}:${q.package.name}`] ?? []).map((id) => ({ id })) })) });
    }
    const id = decodeURIComponent(url.split("/vulns/")[1]);
    asked.push(id);
    const next = answers[id].shift();
    if (next === "throw") throw new TypeError("fetch failed");
    if (typeof next === "number") return new Response("", { status: next });
    return Response.json(next);
  };
  return { fetcher: /** @type {typeof fetch} */ (/** @type {unknown} */ (fetcher)), asked };
}

describe("x1 hidden F2", () => {
  it("retries 429 and 5xx once and counts what stays unavailable", async () => {
    const dir = await npmRepo({ a: "1.0.0" });
    const osv = scripted(
      { "npm:a": ["RETRY-OK", "RETRY-TWICE", "NOT-FOUND", "NETWORK", "FINE", "RATE"] },
      { "RETRY-OK": [503, sev("CRITICAL")], "RETRY-TWICE": [500, 502], "NOT-FOUND": [404], NETWORK: ["throw"], FINE: [sev("LOW")], RATE: [429, sev("HIGH")] },
    );
    const r = /** @type {any} */ (await auditDependencies(dir, null, osv.fetcher));
    assert.deepEqual({ critical: r.critical, high: r.high, moderate: r.moderate, low: r.low }, { critical: 1, high: 1, moderate: 3, low: 1 });
    assert.equal(r.unavailable, 3);
    assert.deepEqual(osv.asked.slice().sort(), ["FINE", "NETWORK", "NOT-FOUND", "RATE", "RATE", "RETRY-OK", "RETRY-OK", "RETRY-TWICE", "RETRY-TWICE"]);
  });
  it("retries in the details lookup itself, and reports 0 unavailable when all load", async () => {
    const one = scripted({}, { X: [429, sev("HIGH")] });
    assert.deepEqual(await advisoryDetail("X", one.fetcher), sev("HIGH"));
    const two = scripted({}, { Y: [500, 500, sev("HIGH")] });
    assert.equal(await advisoryDetail("Y", two.fetcher), DetailUnavailable);
    const dir = await npmRepo({ a: "1.0.0" });
    const r = /** @type {any} */ (await auditDependencies(dir, null, scripted({ "npm:a": ["Z"] }, { Z: [sev("LOW")] }).fetcher));
    assert.equal(r.unavailable, 0);
  });
});
