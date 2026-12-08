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

describe("x1 hidden G2", () => {
  it("deduplicates PR paths in order and passes the tidy list on", async () => {
    const { deps } = fakeDeps();
    /** @type {any[]} */
    const seen = [];
    deps.existingSourceFiles = async (/** @type {string} */ _d, /** @type {string[]} */ p) => (seen.push(p), p);
    const r = /** @type {any} */ (await analyzeDir("/repo", { mode: "pr", paths: ["src/b.ts", "src/a.ts", "src/b.ts", "src/a.ts", "src/c.ts"] }, deps));
    assert.deepEqual(seen, [["src/b.ts", "src/a.ts", "src/c.ts"]]);
    assert.deepEqual(Object.keys(r.perFile), ["src/b.ts", "src/a.ts", "src/c.ts"]);
    /** @type {any[]} */
    const checkedOut = [];
    const two = fakeDeps({ checkout: async (/** @type {any} */ t) => (checkedOut.push(t.paths), "/tmp/co") });
    await analyze({ repoUrl: "https://example.invalid/r.git", mode: "pr", paths: ["x.ts", "x.ts", "y.ts"] }, two.deps);
    assert.deepEqual(checkedOut, [["x.ts", "y.ts"]]);
  });
  it("rejects bad paths before any work, naming them", async () => {
    for (const bad of ["/etc/passwd", "src/../../secret.ts", "..", "", 42]) {
      const { deps, calls } = fakeDeps();
      await assert.rejects(analyze({ repoUrl: "https://example.invalid/r.git", mode: "pr", paths: /** @type {any} */ (["ok.ts", bad]) }, deps), (err) => err instanceof AnalyzeInputError && err.message.includes(String(bad)));
      assert.deepEqual(calls, []);
      await assert.rejects(analyzeDir("/repo", { mode: "pr", paths: /** @type {any} */ ([bad]) }, deps), AnalyzeInputError);
      assert.deepEqual(calls, []);
    }
    assert.ok(true);
  });
  it("limits PR paths to 1000 distinct ones and leaves snapshot mode alone", async () => {
    const many = Array.from({ length: 1001 }, (_, i) => `f${i}.ts`);
    await assert.rejects(analyzeDir("/repo", { mode: "pr", paths: many }, fakeDeps().deps), (err) => err instanceof AnalyzeInputError && /1000/.test(err.message));
    const fine = /** @type {any} */ (await analyzeDir("/repo", { mode: "pr", paths: [...many.slice(0, 1000), "f0.ts"] }, fakeDeps().deps));
    assert.equal(fine.files, 1000);
    const snap = /** @type {any} */ (await analyzeDir("/repo", { mode: "snapshot", paths: ["/abs.ts"] }, fakeDeps().deps));
    assert.equal(snap.files, 5);
  });
});
