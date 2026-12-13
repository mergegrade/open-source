// DT (DT-PREREGISTRATION.md): scoring with two local engines under `wrangler dev`, production never
// called, noCache, one request at a time:
//   current = mergegrade-app main 81171d0 (default http://127.0.0.1:8787)
//   revised = branch claude/project-thread-slp3yq e713e50, rubric 2026-12-13-dt (default http://127.0.0.1:8788)
//
//   INTERNAL_TOKEN=… node dt-score.mjs check         30 V2c file versions, current rubric, within 0.1 of v2c-scores.jsonl
//   INTERNAL_TOKEN=… node dt-score.mjs pairs         both sides of every dt-pairs.csv change, current and revised
//   INTERNAL_TOKEN=… node dt-score.mjs v2c           revised rubric on V2c's 143 pairs (descriptive)
//   INTERNAL_TOKEN=… node dt-score.mjs guards <v3>   revised rubric on V1 (originals and I1–I3), V3 (Java) and V4 (its 745 analysed files);
//                                                    plus 20 files of each with the current rubric, against the stored scores
// Every request is a row in dt-scores.jsonl: {set, key, side, rubric, status, score, criteria, lines, inputTokens}.
// Resumable. Stops before the running cost, everything included, would pass US$8.
import { appendFileSync, existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { parseCsv } from "../validity-study/csv.mjs";
import { changes, changeKey } from "./v2-score.mjs";
import { parseKey } from "./v2c-score.mjs";
import { seeded } from "./v6d-score.mjs";
import { score } from "./v6-score.mjs";

const OUT = "dt-scores.jsonl";
export const PRICE_PER_TOKEN = 0.24e-6;
export const CAP_USD = 8;
const SEED = 20261225;
const TOLERANCE = 0.1;
const BASES = { current: process.env.DT_CURRENT ?? "http://127.0.0.1:8787", revised: process.env.DT_REVISED ?? "http://127.0.0.1:8788" };

const jsonl = (f) => (existsSync(f) ? readFileSync(f, "utf8").trim().split("\n").filter(Boolean).map((l) => JSON.parse(l)) : []);
export const rowId = (r) => `${r.set}|${r.rubric}|${r.side}|${r.key}`;
export const spent = (rows) => rows.reduce((s, r) => s + (r.inputTokens ?? 0) * PRICE_PER_TOKEN, 0);
const estimate = (text) => (1500 + Math.ceil(text.length / 3)) * PRICE_PER_TOKEN;

async function raw(repo, rev, path, missingOk = false) {
  for (let attempt = 1; ; attempt++) {
    const res = await fetch(`https://raw.githubusercontent.com/${repo}/${rev}/${path.split("/").map(encodeURIComponent).join("/")}`);
    if (res.ok) return res.text();
    if (res.status === 404 && missingOk) return null;
    if (attempt >= 3) throw new Error(`${res.status} fetching ${repo}@${rev}:${path}`);
    await new Promise((r) => setTimeout(r, 3000 * attempt));
  }
}

/** Runs jobs ({set, key, side, rubric, path, name, text: () => Promise<string|null>, expected?}) not yet in OUT. */
async function run(jobs, token) {
  const rows = jsonl(OUT);
  const done = new Set(rows.map(rowId));
  let cost = spent(rows);
  const todo = jobs.filter((j) => !done.has(rowId(j)));
  console.log(`${todo.length} requests to make (${jobs.length - todo.length} done), US$${cost.toFixed(3)} spent`);
  for (const [i, j] of todo.entries()) {
    const text = await j.text();
    let result;
    if (text === null) result = { status: "missing" };
    else {
      if (cost + estimate(text) > CAP_USD) throw new Error(`stopping: the next request would pass US$${CAP_USD} (spent ${cost.toFixed(3)})`);
      result = await score(BASES[j.rubric], token, j.path, text, j.name);
    }
    const row = { set: j.set, key: j.key, side: j.side, rubric: j.rubric, ...(j.expected !== undefined ? { expected: j.expected } : {}), status: result.status, score: result.score ?? null, criteria: result.criteria ?? null, lines: result.lines ?? null, inputTokens: result.inputTokens ?? null, at: new Date().toISOString() };
    appendFileSync(OUT, `${JSON.stringify(row)}\n`);
    cost += spent([row]);
    if (i % 50 === 0) console.log(`${row.at} ${i + 1}/${todo.length} ${j.set} ${j.rubric} ${row.status} ${row.score} US$${cost.toFixed(3)}`);
  }
  console.log(`US$${cost.toFixed(3)} spent in all`);
}

/** The engine check: 30 V2c file versions in a seeded order, current rubric. */
export function checkJobs(v2cScores, v2cPairs) {
  const parentOf = new Map(v2cPairs.map((r) => [changeKey(r), r.parent]));
  const all = v2cScores.flatMap((s) => ["before", "after"].filter((side) => s[side].status === "scored").map((side) => ({ key: s.key, side, expected: s[side].score })));
  return seeded(all, SEED).slice(0, 30).map((j) => {
    const k = parseKey(j.key);
    return { set: "check", key: j.key, side: j.side, rubric: "current", path: k.path, expected: j.expected, text: () => raw(k.repo, j.side === "after" ? k.sha : parentOf.get(j.key), k.path) };
  });
}

function check(token) {
  return run(checkJobs(jsonl("v2c-scores.jsonl"), parseCsv(readFileSync("v2c-pairs.csv", "utf8"))), token).then(() => {
    const res = jsonl(OUT).filter((r) => r.set === "check");
    const off = res.filter((r) => r.status !== "scored" || Math.abs(r.score - r.expected) > TOLERANCE + 1e-9);
    console.log(`engine check: ${res.length - off.length}/${res.length} within ${TOLERANCE}`);
    if (off.length >= 3) throw new Error("engine check failed: 3 or more versions off");
  });
}

function pairs(token, file = "dt-pairs.csv", set = "pairs", rubrics = ["current", "revised"]) {
  const jobs = [];
  for (const r of changes(parseCsv(readFileSync(file, "utf8")))) {
    for (const side of ["before", "after"]) {
      const rev = side === "after" ? r.sha : r.parent;
      let cached;
      const text = () => (cached ??= raw(r.repo, rev, r.path));
      for (const rubric of rubrics) jobs.push({ set, key: changeKey(r), side, rubric, path: r.path, text });
    }
  }
  return run(jobs, token);
}

const extOf = (path) => path.match(/\.[^./]+$/)[0];

function guards(token, v3dir) {
  if (!v3dir) throw new Error("guards needs the V3 data folder");
  const jobs = [];
  // V1: each original and each applicable invariance variant (I1–I3), as V1 sent them (no languageName).
  const sample = parseCsv(readFileSync("sample.csv", "utf8"));
  const pathOf = new Map(sample.map((s) => [s.id, s.path]));
  const manifest = parseCsv(readFileSync("manifest.csv", "utf8"));
  const v1 = [...sample.map((s) => ({ id: s.id, kind: "O" })), ...manifest.filter((m) => /^I[123]$/.test(m.kind) && m.applicable === "1").map((m) => ({ id: m.id, kind: m.kind }))];
  const v1Job = (x, rubric, expected) => ({
    set: "v1", key: `${x.id}:${x.kind}`, side: "file", rubric, path: pathOf.get(x.id), expected,
    text: async () => readFileSync(x.kind === "O" ? `work/src/${x.id}${extOf(pathOf.get(x.id))}` : `work/variants/${x.id}/${x.kind}${extOf(pathOf.get(x.id))}`, "utf8"),
  });
  for (const x of v1) jobs.push(v1Job(x, "revised"));
  const v1Stored = new Map(jsonl("scores.jsonl").filter((r) => r.kind === "O" && r.rep === 0 && r.status === "scored").map((r) => [r.id, r.score]));
  for (const x of seeded(sample.filter((s) => v1Stored.has(s.id)), SEED).slice(0, 20)) jobs.push(v1Job({ id: x.id, kind: "O" }, "current", v1Stored.get(x.id)));
  // V3: every listed Java file, as Java.
  const v3 = parseCsv(readFileSync("v3-files.csv", "utf8"));
  const v3Stored = new Map(jsonl("v3-scores.jsonl").filter((r) => r.status === "scored").map((r) => [r.file, r.score]));
  const v3Job = (f, rubric, expected) => ({ set: "v3", key: f.file, side: "file", rubric, path: f.source, name: "Java", expected, text: async () => readFileSync(join(v3dir, f.source), "utf8") });
  for (const f of v3) jobs.push(v3Job(f, "revised"));
  for (const f of seeded(v3.filter((x) => v3Stored.has(x.file)), SEED).slice(0, 20)) jobs.push(v3Job(f, "current", v3Stored.get(f.file)));
  // V4: every listed file at its PR's reference commit, as V4 sent them (no languageName).
  const refs = new Map(parseCsv(readFileSync("v4-prs.csv", "utf8")).map((p) => [`${p.repo}#${p.pr}`, p.ref]));
  // Only the 745 files of V4's analysis (informative PRs, flagged or clean): dt-v4-keys.txt.
  const keep = new Set(readFileSync("dt-v4-keys.txt", "utf8").trim().split("\n"));
  const v4 = parseCsv(readFileSync("v4-files.csv", "utf8")).filter((f) => keep.has(`${f.repo}#${f.pr}:${f.path}`));
  const v4Stored = new Map(jsonl("v4-scores.jsonl").filter((r) => r.status === "scored").map((r) => [r.key, r.score]));
  const v4Key = (f) => `${f.repo}#${f.pr}:${f.path}`;
  const v4Job = (f, rubric, expected) => ({ set: "v4", key: v4Key(f), side: "file", rubric, path: f.path, expected, text: () => raw(f.repo, refs.get(`${f.repo}#${f.pr}`), f.path, true) });
  const seen = new Set();
  for (const f of v4) if (!seen.has(v4Key(f)) && seen.add(v4Key(f))) jobs.push(v4Job(f, "revised"));
  for (const f of seeded(v4.filter((x) => v4Stored.has(v4Key(x))), SEED).slice(0, 20)) jobs.push(v4Job(f, "current", v4Stored.get(v4Key(f))));
  return run(jobs, token);
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const [mode, arg] = process.argv.slice(2);
  const token = process.env.INTERNAL_TOKEN;
  if (!token) throw new Error("INTERNAL_TOKEN is not set");
  for (const b of Object.values(BASES)) if (!/^http:\/\/(127\.0\.0\.1|localhost):\d+$/.test(b)) throw new Error("DT scores with local engines only");
  if (mode === "check") await check(token);
  else if (mode === "pairs") await pairs(token);
  else if (mode === "v2c") await pairs(token, "v2c-pairs.csv", "v2c", ["revised"]);
  else if (mode === "guards") await guards(token, arg);
  else throw new Error("usage: node dt-score.mjs check | pairs | v2c | guards <v3 data>");
}
