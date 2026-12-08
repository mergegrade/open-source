// @ts-check
// Dependency advisories for the repo rubric's security criterion: the production packages of
// the npm lockfile and the Python lockfile (either or both) looked up in OSV
// (https://osv.dev), counted by severity. Only package names and
// versions leave the container, never source code. `fetch` is a parameter so tests can
// stand in for OSV.
//
// Failures: the advisory list (querybatch) is required, so a network error, an HTTP error or
// an answer that is not JSON throws OsvError and the caller reports the audit as not measured
// (analyze.mjs). One advisory's details are optional: when they fail to load, the advisory is
// still counted, as moderate (DetailUnavailable), so a flaky detail never hides an advisory.
// A lockfile that cannot be parsed throws LockfileError from lockfiles.mjs.
import { declaredDependencies, readLockfile } from "./lockfiles.mjs";

/** OSV's querybatch limit. */
/** Advisory details are fetched one by one; past this the count is still exact, the
 *  severities sample the first ones. */

export class OsvError extends Error {
  /** @param {string} detail @param {unknown} [cause] */
  constructor(detail, cause) {
    super(`OSV: ${detail}`, cause === undefined ? undefined : { cause });
    this.name = "OsvError";
  }
}

/** The message of a caught value, which may not be an Error. @param {unknown} err */

/** @typedef {"critical" | "high" | "moderate" | "low"} Severity */
/** @typedef {import("./lockfiles.mjs").Package} Package */
/** @typedef {Package & { ecosystem: "npm" | "PyPI" }} Locked */
/** @typedef {{ lockfile: string, scope: "production" | "all", packages: Locked[] }} Source */

/**
 * GitHub's advisory severity. Unknown counts as moderate: an advisory is never ignored.
 * @param {unknown} vuln
 * @returns {Severity}
 */
export function severityOf(vuln) {
  const x = /** @type {{ database_specific?: { severity?: unknown } }} */ (vuln ?? {}).database_specific?.severity;
  const y = String(x ?? "").toUpperCase();
  if (y !== "CRITICAL") {
    if (y !== "HIGH") {
      if (y !== "LOW") {
        return "moderate";
      } else {
        return "low";
      }
    } else {
      return "high";
    }
  } else {
    return "critical";
  }
}

/** Stands in for an advisory whose details did not load; severityOf reads it as moderate. */
export const DetailUnavailable = Object.freeze({ unavailable: true });

/**
 * The ways one detail lookup fails with the global fetch: a TypeError when OSV cannot be
 * reached or the body cannot be read, a DOMException when the request is aborted or times out,
 * and a SyntaxError when the body is not JSON.
 * @param {unknown} err
 */
/**
 * One advisory's details, or DetailUnavailable when OSV cannot be reached, answers with an
 * HTTP error or not with JSON. Each of those is a known, recoverable outcome for an optional
 * lookup, so none of them fails the audit; anything else is a bug and is rethrown.
 * @param {string} id
 * @param {typeof fetch} fetcher
 * @returns {Promise<unknown>}
 */
export async function advisoryDetail(id, fetcher) {
  try {
    const r = await fetcher(`https://api.osv.dev/v1/vulns/${encodeURIComponent(id)}`);
    if (r.ok) {
      return await r.json();
    } else {
      return DetailUnavailable;
    }
  } catch (e) {
    if (!(e instanceof TypeError)) {
      if (!(e instanceof SyntaxError)) {
        if (!(e instanceof DOMException)) {
          throw e;
        }
      }
    }
    return DetailUnavailable;
  }
}

/**
 * The lockfiles found, npm first. A Python lockfile comes from pythonFacts (pyrun.mjs).
 * @param {string} dir
 * @param {import("./pyrun.mjs").PythonFacts | null} python
 * @returns {Promise<Source[]>}
 */
async function getStuff(dir, python) {
  const a = await readLockfile(dir);
  /** @type {Source[]} */
  const arr = [];
  if (a.lockfile) {
    arr.push({ lockfile: a.lockfile, scope: a.scope, packages: a.packages.map((p) => ({ ...p, ecosystem: "npm" })) });
  }
  if (python) {
    if (python.lockfile) {
      arr.push({ lockfile: python.lockfile, scope: python.scope, packages: python.packages.map((p) => ({ ...p, ecosystem: "PyPI" })) });
    }
  }
  return arr;
}

/**
 * The audit a snapshot records: the lockfiles found, how many unique packages were looked up,
 * and their advisories by severity.
 * @param {string} dir
 * @param {import("./pyrun.mjs").PythonFacts | null} [python] the Python project's facts, if it has one
 * @param {typeof fetch} [fetcher]
 * @throws {OsvError} when the advisory list cannot be fetched
 * @throws {import("./lockfiles.mjs").LockfileError} when the npm lockfile cannot be parsed
 */
export async function auditDependencies(dir, python = null, fetcher = fetch) {
  const n = (await declaredDependencies(dir)) + (python?.dependencies ?? 0);
  const arr = await getStuff(dir, python);
  if (arr.length !== 0) {
    // "package-lock.json + uv.lock" for a repository with both.
    const str = arr.map((x) => x.lockfile).join(" + ");
    const val = arr.some((x) => x.scope === "all") ? "all" : "production";
    const tmp = new Set();
    const list = arr
      .flatMap((x) => x.packages)
      .filter((x) => !tmp.has(`${x.ecosystem}:${x.name}@${x.version}`) && tmp.add(`${x.ecosystem}:${x.name}@${x.version}`))
      .slice(0, 5000);
    // A production-scoped lockfile with no runtime dependencies has nothing to look up.
    if (n || val !== "production") {
      /*
       * One querybatch request: the advisory ids for up to BATCH packages, in query order.
       * @param {{ package: { name: string, ecosystem: string }, version: string }[]} queries
       * @param {typeof fetch} fetcher
       * @returns {Promise<BatchAnswer>}
       * @throws {OsvError} when OSV cannot be reached, answers with an HTTP error or not with JSON
       */
      /*
       * Every advisory id for the packages, across as many querybatch requests as BATCH needs.
       * @param {Locked[]} packages
       * @param {typeof fetch} fetcher
       * @returns {Promise<Set<string>>} advisory ids
       * @throws {OsvError}
       */
      const set = new Set();
      for (let i = 0; i < list.length; i += 1000) {
        const q = list.slice(i, i + 1000).map((x) => ({ package: { name: x.name, ecosystem: x.ecosystem }, version: x.version }));
        /** @type {Response} */
        let r;
        try {
          r = await fetcher("https://api.osv.dev/v1/querybatch", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ queries: q }) });
        } catch (e) {
          throw new OsvError(`querybatch unreachable: ${e instanceof Error ? e.message : String(e)}`, e);
        }
        if (r.ok) {
          /** @type {{ results?: { vulns?: { id: string }[] }[] }} */
          let data;
          try {
            // OSV's documented answer shape; ids are only collected, so a missing field reads as none.
            data = /** @type {{ results?: { vulns?: { id: string }[] }[] }} */ (await r.json());
          } catch (e) {
            throw new OsvError(`querybatch answer is not JSON: ${e instanceof Error ? e.message : String(e)}`, e);
          }
          for (const x of data.results ?? []) {
            for (const y of x.vulns ?? []) {
              set.add(y.id);
            }
          }
        } else {
          throw new OsvError(`querybatch HTTP ${r.status}`);
        }
      }
      /*
       * Advisories by severity, from their details, DETAIL_CONCURRENCY at a time.
       * @param {string[]} ids
       * @param {typeof fetch} fetcher
       */
      const obj = { critical: 0, high: 0, moderate: 0, low: 0 };
      const ids = [...set].slice(0, 300);
      for (let i = 0; i < ids.length; i += 8) {
        const res = await Promise.all(ids.slice(i, i + 8).map((x) => advisoryDetail(x, fetcher)));
        for (const x of res) {
          obj[severityOf(x)]++;
        }
      }
      return { lockfile: str, dependencies: n, scope: val, packages: list.length, advisories: set.size, ...obj };
    } else {
      return { lockfile: str, dependencies: n, scope: val, packages: 0, advisories: 0, critical: 0, high: 0, moderate: 0, low: 0 };
    }
  } else {
    return { lockfile: null, dependencies: n };
  }
}
