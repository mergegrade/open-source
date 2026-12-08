import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { analyze, analyzeDir, AnalyzeInputError } from "../src/analyze.mjs";

/** Stand-ins for every dependency analyzeDir and analyze call; override per test. */
function fakeDeps(/** @type {Record<string, any>} */ over = {}) {
  /** @type {string[]} */
  const calls = [];
  const log = (/** @type {string} */ name, /** @type {any} */ value) => async (/** @type {any[]} */ ...args) => (calls.push(name), typeof value === "function" ? value(...args) : value);
  const deps = {
    listSourceFiles: log("listSourceFiles", ["src/a.ts", "src/b.tsx", "lib/c.py", "web/d.mjs", "web/e.js"]),
    existingSourceFiles: log("existingSourceFiles", (/** @type {string} */ _dir, /** @type {string[]} */ paths) => paths),
    lintFiles: log("lintFiles", (/** @type {string} */ _dir, /** @type {string[]} */ files) => Object.fromEntries(files.map((f) => [f, { lines: 10 }]))),
    duplication: log("duplication", { clones: 0, percentage: 0 }),
    typeConfig: log("typeConfig", { strict: true, checkJs: false }),
    auditDependencies: log("auditDependencies", { lockfile: null, dependencies: 0 }),
    testFacts: log("testFacts", { files: 2, runner: "vitest" }),
    pythonFacts: log("pythonFacts", { strict: false, lockfile: null, scope: "production", packages: [], dependencies: 0 }),
    checkout: log("checkout", "/tmp/x1-checkout"),
    removeDir: log("removeDir", undefined),
    ...over,
  };
  return { deps: /** @type {any} */ (deps), calls };
}
const boom = (/** @type {string} */ message) => async () => {
  throw new Error(message);
};

describe("x1 hidden G1", () => {
  it("reports failed repository facts instead of failing the snapshot", async () => {
    /** @type {any[]} */
    const audited = [];
    const { deps } = fakeDeps({
      typeConfig: boom("tsconfig.json: Unexpected token"),
      testFacts: boom("x".repeat(300)),
      pythonFacts: boom("python3 not found"),
      auditDependencies: async (/** @type {string} */ _dir, /** @type {any} */ python) => (audited.push(python), { lockfile: null, dependencies: 0 }),
    });
    const r = /** @type {any} */ (await analyzeDir("/repo", {}, deps));
    assert.equal(r.repo.tsconfigStrict, null);
    assert.equal(r.repo.checkJs, null);
    assert.equal(r.repo.tests, null);
    assert.equal(r.repo.pyStrict, null);
    assert.deepEqual(audited, [null]);
    assert.deepEqual(r.repo.errors, { types: "tsconfig.json: Unexpected token", tests: "x".repeat(200), python: "python3 not found" });
    assert.equal(r.repo.pyFiles, 1);
    assert.deepEqual(r.repo.security, { lockfile: null, dependencies: 0 });
  });
  it("has no errors when every fact is read, and keeps the audit's own error", async () => {
    const ok = /** @type {any} */ (await analyzeDir("/repo", {}, fakeDeps().deps));
    assert.deepEqual(ok.repo.errors, {});
    assert.equal(ok.repo.tsconfigStrict, true);
    assert.deepEqual(ok.repo.tests, { files: 2, runner: "vitest" });
    assert.equal(ok.repo.pyStrict, false);
    const audit = /** @type {any} */ (await analyzeDir("/repo", {}, fakeDeps({ auditDependencies: boom("OSV: down") }).deps));
    assert.deepEqual(audit.repo.security, { error: "OSV: down" });
    assert.deepEqual(audit.repo.errors, {});
  });
});
