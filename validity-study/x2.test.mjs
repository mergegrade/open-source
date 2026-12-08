import assert from "node:assert/strict";
import { test } from "node:test";
import { addedValue, analyze, authorCounts, changeRows, clusteredOls, effect, foldOf, isBot, isSource, parseLog, sizeCells, toEvents, verdict, x2Markdown } from "./x2.mjs";

const LOG = [
  "@@aaa\t2026-06-10T10:00:00Z\tdev@x.org\tDev\tfix: handle empty input",
  "3\t1\tsrc/a.ts",
  "10\t0\tsrc/b.ts",
  "2\t2\tsrc/a.test.ts",
  "-\t-\tlogo.png",
  "",
  "@@bbb\t2026-07-01T10:00:00Z\tbot@x.org\trenovate[bot]\tchore: bump",
  "1\t1\tsrc/a.ts",
  "@@ccc\t2026-12-01T10:00:00Z\tdev@x.org\tDev\tfeat: late",
  "1\t1\tsrc/a.ts",
].join("\n");

test("parseLog reads commits and numstat, binary as null churn", () => {
  const commits = parseLog(LOG);
  assert.equal(commits.length, 3);
  assert.deepEqual(commits[0].files.map((f) => f.churn), [4, 10, 4, null]);
  assert.equal(commits[0].subject, "fix: handle empty input");
});

test("isSource keeps authored source and drops tests, declarations and build output", () => {
  assert.ok(isSource("src/a.ts"));
  assert.ok(isSource("pkg/mod.py"));
  for (const p of ["src/a.test.ts", "tests/x.py", "pkg/test_x.py", "pkg/x_test.py", "types/a.d.ts", "dist/a.js", "a.min.js", "README.md", "src/__tests__/a.js"]) assert.ok(!isSource(p), p);
});

test("isBot matches bot names and emails", () => {
  assert.ok(isBot("renovate[bot]", "x"));
  assert.ok(isBot("Someone", "49699333+dependabot[bot]@users.noreply.github.com"));
  assert.ok(!isBot("Dev", "dev@x.org"));
});

test("changeRows counts other source files, drops bots and commits after the window", () => {
  const rows = changeRows("o/r", parseLog(LOG), new Set(["src/a.ts"]), authorCounts(["dev@x.org", "dev@x.org"]));
  assert.equal(rows.length, 1);
  assert.deepEqual(rows[0], { repo: "o/r", path: "src/a.ts", sha: "aaa", date: "2026-06-10T10:00:00Z", fix: 1, authorPrior: 2, files: 4, breadth: 1, churn: 4 });
});

test("changeRows drops commits that change more than 100 files", () => {
  const files = Array.from({ length: 101 }, (_, i) => ({ path: `src/f${i}.ts`, churn: 1 }));
  const commits = [{ sha: "x", date: "2026-06-02T00:00:00Z", email: "d", name: "d", subject: "move", files }];
  assert.equal(changeRows("o/r", commits, new Set(["src/f0.ts"]), new Map()).length, 0);
});

test("clusteredOls recovers a known slope", () => {
  const X = Array.from({ length: 40 }, (_, i) => [i % 10]);
  const y = X.map(([x], i) => 2 + 0.5 * x + (i % 2 ? 0.1 : -0.1));
  const [intercept, slope] = clusteredOls(X, y, X.map((_, i) => `c${i % 8}`));
  assert.ok(Math.abs(intercept.coef - 2) < 0.1);
  assert.ok(Math.abs(slope.coef - 0.5) < 0.02);
  assert.ok(slope.se >= 0);
});

test("verdict follows the preregistered rule", () => {
  const n = { events: 600, files: 250 };
  assert.equal(verdict({ ...n, ratio: 0.9, low: 0.85, high: 0.96 }), "narrower changes");
  assert.equal(verdict({ ...n, ratio: 1.0, low: 0.97, high: 1.03 }), "no meaningful effect");
  assert.equal(verdict({ ...n, ratio: 1.1, low: 1.02, high: 1.2 }), "wider changes");
  assert.equal(verdict({ ...n, ratio: 0.97, low: 0.9, high: 1.04 }), "inconclusive");
  assert.equal(verdict({ events: 100, files: 50, ratio: 0.5, low: 0.4, high: 0.6 }), "underpowered");
});

test("foldOf is stable and in range", () => {
  assert.equal(foldOf("a\u0000b"), foldOf("a\u0000b"));
  assert.ok(foldOf("x") >= 0 && foldOf("x") < 5);
});

/** Synthetic events where breadth falls with score and grows with size, so the effect is known. */
function synthetic(scoreEffect) {
  const scores = [], prior = [], changes = [];
  for (let f = 0; f < 60; f++) {
    const repo = f % 2 ? "o/one" : "o/two";
    const path = `src/f${f}.ts`;
    const score = 40 + (f * 7) % 55;
    const lines = 20 + ((f * 13) % 400);
    scores.push({ repo, path, score: String(score), lines: String(lines) });
    prior.push({ repo, path, priorCommits: String(f % 4) });
    for (let k = 0; k < 4; k++) {
      const noise = ((f * 5 + k * 3) % 7) / 10;
      const breadth = Math.max(0, Math.round(Math.exp(0.3 * Math.log(lines) + scoreEffect * (score / 10) + noise) - 1));
      changes.push({ repo, path, sha: `s${f}${k}`, date: "2026-07-01", fix: String(k % 2), authorPrior: String(k), files: String(breadth + 1), breadth: String(breadth), churn: String(5 + k) });
    }
  }
  return { changes, scores, prior };
}

test("toEvents joins and refuses a file without prior activity", () => {
  const { changes, scores, prior } = synthetic(0);
  const events = toEvents(changes, { scores, prior });
  assert.equal(events.length, 240);
  assert.equal(events[0].fullLookback, true);
  assert.throws(() => toEvents(changes, { scores, prior: prior.slice(1) }), /missing from prior/);
  assert.throws(() => toEvents([{ ...changes[0], path: "nope.ts" }], { scores, prior }), /not a graded file/);
});

test("effect finds a negative score effect as a ratio below 1", () => {
  const { changes, scores, prior } = synthetic(-0.2);
  const r = effect(toEvents(changes, { scores, prior }));
  assert.ok(r.ratio < 0.95, String(r.ratio));
  assert.equal(r.files, 60);
});

test("sizeCells puts every event of a repository in one of five cells", () => {
  const { changes, scores, prior } = synthetic(0);
  const events = toEvents(changes, { scores, prior });
  const cell = sizeCells(events);
  const cells = new Set(events.map(cell));
  assert.ok(cells.size <= 10 && cells.size >= 6);
});

test("analyze and x2Markdown report every block", () => {
  const { changes, scores, prior } = synthetic(-0.1);
  const events = toEvents(changes, { scores, prior });
  const a = analyze(events);
  assert.equal(a.sensitivity.length, 6);
  assert.equal(a.verdict, "underpowered");
  assert.ok(Number.isFinite(addedValue(events).reduction));
  const md = x2Markdown(a);
  assert.match(md, /Verdict \(preregistered rule\): underpowered/);
  assert.match(md, /Exploratory/);
});

test("changeRows compares dates as instants, not strings", () => {
  const commits = [{ sha: "x", date: "2026-11-27T20:00:00-07:00", email: "d", name: "d", subject: "late", files: [{ path: "src/a.ts", churn: 1 }] }];
  assert.equal(changeRows("o/r", commits, new Set(["src/a.ts"]), new Map()).length, 0);
});

test("addedValue survives a repository that a training fold does not contain", () => {
  const { changes, scores, prior } = synthetic(-0.1);
  const lone = { repo: "o/lone", path: "src/z.ts" };
  scores.push({ ...lone, score: "70", lines: "50" });
  prior.push({ ...lone, priorCommits: "1" });
  changes.push({ ...lone, sha: "z", date: "2026-07-01", fix: "0", authorPrior: "1", files: "2", breadth: "1", churn: "3" });
  const r = addedValue(toEvents(changes, { scores, prior }));
  assert.ok(Number.isFinite(r.reduction));
});
