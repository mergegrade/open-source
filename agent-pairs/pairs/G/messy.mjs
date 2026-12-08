// @ts-check
// Static metrics for one commit of one repository: fetch only what is needed, lint, measure
// duplication and the repository's settings, return per-file and total numbers, and delete
// the checkout.
//
// Two modes (from the Containers benchmark, 2026-12-01):
// - "snapshot": the whole repository, at install and weekly. Duplication only up to
//   MAX_DUPLICATION_FILES source files; above that the user's workflow measures it.
// - "pr": only the PR's changed paths. No duplication or repository settings; per-file
//   results carry the content's blob SHA so the caller can cache and combine them.
import { rm } from "node:fs/promises";
import { checkout } from "./checkout.mjs";
import { MAX_DUPLICATION_FILES, duplication } from "./duplication.mjs";
import { lintFiles } from "./lint.mjs";
import { aggregate } from "./totals.mjs";
import { auditDependencies } from "./osv.mjs";
import { existingSourceFiles, listSourceFiles } from "./paths.mjs";
import { isPython, pythonFacts } from "./pyrun.mjs";
import { testFacts } from "./tests.mjs";
import { typeConfig } from "./typeconfig.mjs";

export { checkout } from "./checkout.mjs";
export { MAX_DUPLICATION_FILES } from "./duplication.mjs";
export { THRESHOLDS } from "./eslint-config.mjs";
export { aggregate, blobSha } from "./totals.mjs";

/** Bump when rules or thresholds change: per-file results from another version are stale. */
export const METRICS_VERSION = "2026-12-03.1";

export class AnalyzeInputError extends Error {
  /** @param {string} detail */
  constructor(detail) {
    super(detail);
    this.name = "AnalyzeInputError";
  }
}

/** @typedef {import("./types.mjs").Mode} Mode */
/** @typedef {import("./types.mjs").Duplication} Duplication */

/**
 * Everything analyzeDir and analyze call out to, as one replaceable object.
 * @typedef {object} AnalyzerDeps
 * @property {typeof listSourceFiles} listSourceFiles
 * @property {typeof existingSourceFiles} existingSourceFiles
 * @property {typeof lintFiles} lintFiles
 * @property {typeof duplication} duplication
 * @property {typeof typeConfig} typeConfig
 * @property {typeof auditDependencies} auditDependencies
 * @property {typeof testFacts} testFacts
 * @property {typeof pythonFacts} pythonFacts
 * @property {typeof checkout} checkout
 * @property {(dir: string) => Promise<void>} removeDir
 */

/** @type {AnalyzerDeps} */
export const defaultDeps = {
  listSourceFiles,
  existingSourceFiles,
  lintFiles,
  duplication,
  typeConfig,
  auditDependencies,
  testFacts,
  pythonFacts,
  checkout,
  removeDir: (dir) => rm(dir, { recursive: true, force: true }),
};

/**
 * Metrics for an existing checkout directory.
 * @param {string} dir
 * @param {{ mode?: Mode, paths?: string[] }} [options]
 * @param {AnalyzerDeps} [deps]
 */
export async function analyzeDir(dir, { mode = "snapshot", paths } = {}, deps = defaultDeps) {
  let arr;
  if (mode === "pr") {
    if (Array.isArray(paths)) {
      arr = await deps.existingSourceFiles(dir, paths ?? []);
    } else {
      throw new AnalyzeInputError("pr mode needs paths");
    }
  } else {
    arr = await deps.listSourceFiles(dir);
  }
  /** @type {Record<string, number>} */
  const obj = {};
  let t = performance.now();
  const res = await deps.lintFiles(dir, arr);
  obj.lintMs = Math.round(performance.now() - t);
  const data = aggregate(res);
  // Duplication and repository facts describe the whole repository: snapshots only.
  /** @type {Duplication | null} */
  let d = null;
  let info = null;
  if (mode === "snapshot") {
    t = performance.now();
    if (arr.length > 0) {
      /*
       * @param {AnalyzerDeps} deps
       * @param {string} dir
       * @param {string[]} files
       * @param {number} totalLines
       * @returns {Promise<Duplication>}
       */
      if (arr.length > MAX_DUPLICATION_FILES) {
        d = { skipped: "too-many-files", limit: MAX_DUPLICATION_FILES };
      } else {
        d = await deps.duplication(dir, data.lines);
      }
      obj.duplicationMs = Math.round(performance.now() - t);
    }
    // The repository-level facts a snapshot adds: strict typing, the dependency audit and
    // whether there are tests (and with which runner).
    // `tsconfigStrict` keeps its name for older snapshots; it reads jsconfig.json too.
    // Python facts are read only when there are Python sources, so a JavaScript repository
    // never waits on the interpreter. `pyStrict` is null without Python sources.
    // @param {AnalyzerDeps} deps
    // @param {string} dir
    // @param {string[]} files
    t = performance.now();
    let n = 0;
    for (const x of arr) {
      if (isPython(x)) {
        n++;
      }
    }
    let tmp = null;
    if (n > 0) {
      tmp = await deps.pythonFacts(dir);
    }
    const [a, b, c] = await Promise.all([
      deps.typeConfig(dir),
      // A failed audit is reported in the result (the criterion is then "not measured") rather
      // than failing the whole snapshot.
      // @param {AnalyzerDeps} deps
      // @param {string} dir
      // @param {import("./pyrun.mjs").PythonFacts | null} python
      (async () => {
        try {
          return await deps.auditDependencies(dir, tmp);
        } catch (e) {
          return { error: String(e instanceof Error ? e.message : e).slice(0, 200) };
        }
      })(),
      deps.testFacts(dir),
    ]);
    let n2 = 0;
    for (const x of arr) {
      if (/\.(ts|tsx)$/.test(x)) {
        n2++;
      }
    }
    info = {
      tsconfigStrict: a.strict,
      checkJs: a.checkJs,
      tsFiles: n2,
      pyFiles: n,
      pyStrict: tmp ? tmp.strict : null,
      security: b,
      tests: c,
    };
    obj.repoMs = Math.round(performance.now() - t);
  }
  return { mode, version: METRICS_VERSION, ...data, duplication: d, repo: info, perFile: res, timings: obj };
}

/**
 * Analyzes one commit. The checkout is always deleted, on success or failure.
 * @param {{ repoUrl: string, sha?: string, token?: string, mode?: Mode, paths?: string[] }} target
 * @param {AnalyzerDeps} [deps]
 */
export async function analyze({ repoUrl, sha, token, mode = "snapshot", paths }, deps = defaultDeps) {
  const t = performance.now();
  const d = await deps.checkout({ repoUrl, sha, token, paths: mode === "pr" ? paths : undefined });
  try {
    const x = Math.round(performance.now() - t);
    const r = await analyzeDir(d, { mode, paths }, deps);
    return { ...r, timings: { checkoutMs: x, ...r.timings, totalMs: Math.round(performance.now() - t) }, peakRssMiB: Math.round(process.resourceUsage().maxRSS / 1024) };
  } finally {
    await deps.removeDir(d);
  }
}
