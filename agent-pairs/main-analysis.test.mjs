import assert from "node:assert/strict";
import { test } from "node:test";
import { calibrationVerdict } from "./5-calibrate.mjs";
import { readiness, remaining } from "./6-main.mjs";
import { decide, mainMarkdown, mainSummary, sideEffect } from "./main-analysis.mjs";
import { MAIN_PAIRS, random } from "./x1.mjs";

test("decide applies the preregistered rule", () => {
  assert.equal(decide({ ratio: 0.9, low: 0.85, high: 0.96 }), "agents spend less on better-scored code");
  assert.equal(decide({ ratio: 0.94, low: 0.88, high: 1.01 }), "inconclusive");
  assert.equal(decide({ ratio: 0.99, low: 0.96, high: 1.02 }), "no meaningful effect");
  assert.equal(decide({ ratio: 1.0, low: 0.94, high: 1.05 }), "inconclusive");
  assert.equal(decide({ ratio: 1.1, low: 1.05, high: 1.15 }), "inconclusive");
});

function normals(seed) {
  const next = random(seed);
  return () => Math.sqrt(-2 * Math.log(next() + 1e-12)) * Math.cos(2 * Math.PI * next());
}

/** Main-shaped rows: 48 tasks in 12 pairs, 5 reps per side, clean/messy ratio built in. */
function rows({ ratio = 0.9, sdSlope = 0.12, sdE = 0.19, seed = 3, errors = 0 } = {}) {
  const n = normals(seed);
  const out = [];
  MAIN_PAIRS.forEach((p) => p.tasks.forEach((task) => {
    const level = 12 + 0.4 * n();
    const slope = Math.log(ratio) + sdSlope * n();
    for (const side of ["clean", "messy"]) for (let rep = 1; rep <= 5; rep++) {
      const y = Math.exp(level + (side === "clean" ? slope : 0) + sdE * n());
      out.push({ id: `${task}-${side}-${rep}`, pair: p.id, task, side, rep, direction: p.direction, harnessError: out.length < errors ? 1 : 0, passed: 1, inputTokens: Math.round(y), outputTokens: 3000, turns: 15, reads: 5, revisits: 0, edits: 4, editedLines: 30, durationMs: 60000 });
    }
  }));
  return out;
}

test("sideEffect recovers a built-in clean/messy ratio with a CI that covers it", () => {
  const s = sideEffect(rows({ ratio: 0.9 }), "inputTokens", { slope: true });
  assert.equal(s.tasks, 48);
  assert.equal(s.runs, 480);
  assert.ok(s.low < 0.9 && 0.9 < s.high, `${s.low}–${s.high}`);
  assert.ok(s.high - s.low < 0.15, "precision near the sizing target");
  assert.ok(s.slopeSd > 0.05 && s.slopeSd < 0.2, String(s.slopeSd));
  const primary = sideEffect(rows({ ratio: 0.9 }));
  assert.equal(primary.slope, false);
  assert.ok(primary.low < 0.9 && 0.9 < primary.high, `${primary.low}–${primary.high}`);
  assert.ok(primary.high - primary.low < s.high - s.low, "the intercept-only CI is the narrower one");
});

test("harness errors are left out and the summary carries the verdict and splits", () => {
  const r = rows({ ratio: 0.85, errors: 7 });
  const s = mainSummary(r);
  assert.equal(s.harnessErrors, 7);
  assert.equal(s.primary.runs, 473);
  assert.equal(s.verdict, "agents spend less on better-scored code");
  assert.deepEqual(s.byDirection.map((d) => d.tasks), [24, 24]);
  assert.equal(s.pairs.length, 12);
  const md = mainMarkdown(r);
  assert.match(md, /\| ★ inputTokens \| 473 \| 48 \|/);
  assert.match(md, /Verdict \(preregistered rule on input tokens\): agents spend less/);
  assert.match(md, /Direction: refactor/);
  assert.match(md, /Sensitivity: random side slope per task/);
  assert.equal(s.primary.slope, false);
});

test("no effect yields the null verdict when the CI is narrow", () => {
  const s = mainSummary(rows({ ratio: 1.0, sdSlope: 0.02, sdE: 0.05, seed: 11 }));
  assert.equal(s.verdict, "no meaningful effect");
});

test("readiness lists unbuilt pairs and unchecked tasks; remaining keeps schedule order", () => {
  const checks = MAIN_PAIRS.flatMap((p) => p.tasks.flatMap((task) => ["clean", "messy"].map((side) => ({ task, side, problems: task === "D2" && side === "messy" ? "x" : "" }))));
  const problems = readiness(MAIN_PAIRS, checks, (path) => !path.includes("/O/"));
  assert.deepEqual(problems, ["pair O is not built", "task D2 (messy) is not checked ok"]);
  const all = remaining(new Set());
  const first = all[0].id;
  assert.equal(remaining(new Set([first]))[0].id, all[1].id);
  assert.equal(remaining(new Set(), 3).length, 3);
});

test("calibrationVerdict replaces tasks under 3 turns", () => {
  assert.equal(calibrationVerdict({ harnessError: 0, turns: 2, passed: 1 }), "replace: fewer than 3 turns");
  assert.equal(calibrationVerdict({ harnessError: 0, turns: 9, passed: 1 }), "keep");
  assert.equal(calibrationVerdict({ harnessError: 0, turns: 9, passed: 0 }), "check: did not pass");
  assert.equal(calibrationVerdict({ harnessError: 1, turns: 0, passed: 0 }), "check: harness error");
});
