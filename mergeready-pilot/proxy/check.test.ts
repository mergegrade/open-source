// Run: MG_APP_DIR=<mergegrade-app checkout> npx tsx --test mergeready-pilot/proxy/check.test.ts
import assert from "node:assert/strict";
import { join, resolve } from "node:path";
import { test } from "node:test";
import { pathToFileURL } from "node:url";
import { barBase, parseCheckRequest, parseGateMode, renderReply, type ProductCode, type ScoredPair } from "./check";
import { toFileScore } from "./score-proxy";

const APP = resolve(process.env.MG_APP_DIR ?? "../mergegrade-app");
const load = (p: string) => import(pathToFileURL(join(APP, p)).href);

async function product(): Promise<ProductCode> {
  const [gate, prompt, language] = await Promise.all([load("src/feedback/gate.ts"), load("src/feedback/prompt.ts"), load("src/scoring/language.ts")]);
  return { evaluateGate: gate.evaluateGate, fixPrompt: prompt.fixPrompt, isScoredPath: language.isScoredPath };
}

const criteria = (v: number) => ({ cohesion: v, analysability: v, naming: v, error_handling: v, types: v, testability: v, comments: v, dead_code: v, file_length: 5, unchecked_casts: 5 });
const scored = (score: number, v: number) => ({ status: "scored" as const, score, criteria: criteria(v), lines: 120 });

test("parseCheckRequest accepts files and rejects bad shapes", () => {
  assert.deepEqual(parseCheckRequest('{"files":[{"path":"a.py","source":"x","base":null}],"label":"round 1"}'), { files: [{ path: "a.py", source: "x", base: null }], label: "round 1" });
  assert.equal(parseCheckRequest('{"files":[{"path":"a.py"}]}'), null);
  assert.equal(parseCheckRequest("nope"), null);
});

test("a changed file is held to min(start score, 85) and a drop fails with a fix prompt", async () => {
  const p = await product();
  const pairs: ScoredPair[] = [{ path: "src/pkg/core.py", head: scored(70, 3), base: scored(78, 3.4) }];
  const reply = renderReply(p, pairs, 1);
  assert.equal(reply.passed, false);
  assert.match(reply.text, /FAILED/);
  assert.match(reply.text, /70\.0 < 78\.0/);
  assert.match(reply.text, /Fix prompt:/);
  assert.match(reply.text, /1 not graded/);
});

test("a file that keeps its start score passes without a prompt", async () => {
  const p = await product();
  const reply = renderReply(p, [{ path: "src/pkg/core.py", head: scored(78.2, 3.5), base: scored(78, 3.5) }], 0);
  assert.equal(reply.passed, true);
  assert.doesNotMatch(reply.text, /Fix prompt/);
});

test("a new file needs 85", async () => {
  const p = await product();
  assert.equal(renderReply(p, [{ path: "src/new.ts", head: scored(80, 4), base: null }], 0).passed, false);
  assert.equal(renderReply(p, [{ path: "src/new.ts", head: scored(86, 4.3), base: null }], 0).passed, true);
});

test("gate modes move a changed file's bar and keep the start score in the reply", async () => {
  const p = await product();
  const pair: ScoredPair[] = [{ path: "src/pkg/core.py", head: scored(66, 3), base: scored(62, 3) }];
  assert.equal(renderReply(p, pair, 0, "ratchet").passed, true);
  const step = renderReply(p, pair, 0, "step5");
  assert.equal(step.passed, false);
  assert.match(step.text, /66\.0 \(start 62\.0\)/);
  assert.match(step.text, /66\.0 < 67\.0/);
  assert.equal(renderReply(p, [{ ...pair[0], head: scored(66.6, 3) }], 0, "step5").passed, true);
  const abs = renderReply(p, pair, 0, "absolute");
  assert.equal(abs.passed, false);
  assert.match(abs.text, /66\.0 < 85\.0/);
  assert.equal(renderReply(p, [{ ...pair[0], head: scored(85.2, 4.3) }], 0, "absolute").passed, true);
});

test("barBase and parseGateMode", () => {
  assert.equal(barBase(62, "ratchet"), 62);
  assert.equal(barBase(62, "step5"), 67);
  assert.equal(barBase(82, "step5"), 85);
  assert.equal(barBase(40, "absolute"), 85);
  assert.equal(parseGateMode(undefined), "ratchet");
  assert.equal(parseGateMode("absolute"), "absolute");
  assert.throws(() => parseGateMode("85"));
});

test("toFileScore reads the engine answer and rejects malformed ones", () => {
  assert.deepEqual(toFileScore({ result: { status: "scored", score: 80, criteria: { naming: 4 }, lines: 9 } }), { status: "scored", score: 80, criteria: { naming: 4 }, lines: 9 });
  assert.deepEqual(toFileScore({ result: { status: "unscored", reason: "too_long" } }), { status: "unscored", reason: "too_long" });
  assert.throws(() => toFileScore({}));
});
