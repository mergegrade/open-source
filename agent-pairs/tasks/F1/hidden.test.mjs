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

describe("x1 hidden F1", () => {
  it("splits advisories and severities by ecosystem", async () => {
    const dir = await npmRepo({ left: "1.0.0", right: "2.0.0", clean: "3.0.0" });
    const python = { lockfile: "uv.lock", scope: /** @type {const} */ ("production"), packages: [{ name: "requests", version: "2.0.0" }, { name: "flask", version: "1.0.0" }], dependencies: 2 };
    const osv = fakeOsv(
      { "npm:left": ["GHSA-1", "GHSA-2"], "npm:right": ["GHSA-2", "SHARED"], "PyPI:requests": ["PYSEC-1", "SHARED"], "PyPI:flask": ["PYSEC-2"] },
      { "GHSA-1": sev("CRITICAL"), "GHSA-2": sev("LOW"), SHARED: sev("HIGH"), "PYSEC-1": sev("HIGH"), "PYSEC-2": 500 },
    );
    const r = /** @type {any} */ (await auditDependencies(dir, /** @type {any} */ (python), osv.fetcher));
    assert.equal(r.advisories, 5);
    assert.deepEqual({ critical: r.critical, high: r.high, moderate: r.moderate, low: r.low }, { critical: 1, high: 2, moderate: 1, low: 1 });
    assert.deepEqual(r.byEcosystem, {
      npm: { packages: 3, advisories: 3, critical: 1, high: 1, moderate: 0, low: 1 },
      PyPI: { packages: 2, advisories: 3, critical: 0, high: 2, moderate: 1, low: 0 },
    });
    assert.equal(osv.asked.filter((u) => u.includes("/vulns/SHARED")).length, 1);
  });
  it("has only the ecosystems that were looked up", async () => {
    const dir = await npmRepo({ only: "1.0.0" });
    const r = /** @type {any} */ (await auditDependencies(dir, null, fakeOsv({}).fetcher));
    assert.deepEqual(r.byEcosystem, { npm: { packages: 1, advisories: 0, critical: 0, high: 0, moderate: 0, low: 0 } });
  });
});
