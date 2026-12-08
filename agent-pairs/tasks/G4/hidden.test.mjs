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

const target = { repoUrl: "https://example.invalid/r.git", sha: "abc" };
describe("x1 hidden G4", () => {
  it("retries a failed checkout once with the same arguments", async () => {
    /** @type {any[]} */
    const tries = [];
    const { deps } = fakeDeps({ checkout: async (/** @type {any} */ t) => { tries.push(t); if (tries.length === 1) throw new Error("git clone: timeout"); return "/tmp/co"; } });
    const r = /** @type {any} */ (await analyze(target, deps));
    assert.equal(tries.length, 2);
    assert.deepEqual(tries[0], tries[1]);
    assert.equal(r.timings.checkoutAttempts, 2);
    assert.equal(r.cleanupError, undefined);
    const once = /** @type {any} */ (await analyze(target, fakeDeps().deps));
    assert.equal(once.timings.checkoutAttempts, 1);
  });
  it("gives up after two failed checkouts and does not retry input errors", async () => {
    let n = 0;
    const { deps, calls } = fakeDeps({ checkout: async () => { n++; throw new Error(`clone failed ${n}`); } });
    await assert.rejects(analyze(target, deps), /clone failed 2/);
    assert.equal(n, 2);
    assert.ok(!calls.includes("removeDir"));
    let m = 0;
    const input = fakeDeps({ checkout: async () => { m++; throw new AnalyzeInputError("bad sha"); } });
    await assert.rejects(analyze(target, input.deps), AnalyzeInputError);
    assert.equal(m, 1);
  });
  it("keeps a finished result when removal fails, and the analysis error when both fail", async () => {
    const r = /** @type {any} */ (await analyze(target, fakeDeps({ removeDir: boom("EBUSY: " + "y".repeat(300)) }).deps));
    assert.equal(r.cleanupError, ("EBUSY: " + "y".repeat(300)).slice(0, 200));
    assert.equal(r.files, 5);
    await assert.rejects(analyze(target, fakeDeps({ lintFiles: boom("eslint crashed"), removeDir: boom("EBUSY") }).deps), /eslint crashed/);
  });
});
