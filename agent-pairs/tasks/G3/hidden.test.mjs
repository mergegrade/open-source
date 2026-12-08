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

describe("x1 hidden G3", () => {
  const files = ["src/a.ts", "src/b.tsx", "src/c.mts", "src/d.cts", "web/e.js", "web/f.jsx", "web/g.mjs", "web/h.cjs", "lib/i.py", "lib/j.pyi", "native/k.rs", "types/l.d.ts"];
  it("counts files per language in a snapshot and keeps repo facts in step", async () => {
    const r = /** @type {any} */ (await analyzeDir("/repo", {}, fakeDeps({ listSourceFiles: async () => files }).deps));
    assert.deepEqual(r.languages, { typescript: 5, javascript: 4, python: 2, other: 1 });
    assert.equal(r.repo.tsFiles, 5);
    assert.equal(r.repo.jsFiles, 4);
    assert.equal(r.repo.pyFiles, 1);
  });
  it("counts in PR mode too, where there are no repo facts", async () => {
    const r = /** @type {any} */ (await analyzeDir("/repo", { mode: "pr", paths: ["a.ts", "b.py", "c.css"] }, fakeDeps().deps));
    assert.deepEqual(r.languages, { typescript: 1, javascript: 0, python: 1, other: 1 });
    assert.equal(r.repo, null);
    const empty = /** @type {any} */ (await analyzeDir("/repo", {}, fakeDeps({ listSourceFiles: async () => [] }).deps));
    assert.deepEqual(empty.languages, { typescript: 0, javascript: 0, python: 0, other: 0 });
  });
});
