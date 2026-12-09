// V1 sample: 50 TS/JS and 50 Python files of 60–600 lines from M2's scored files, at most 5 per
// repository, stratified by line-count quartile within each language, seed 20261209.
//   node sample.mjs   → sample.csv
import { readFileSync, writeFileSync } from "node:fs";
import { formatCsv, parseCsv } from "../validity-study/csv.mjs";

export const SEED = 20261209;
const PER_LANGUAGE = 50;
const PER_REPO = 5;

/** Deterministic PRNG (mulberry32), so the sample is the same on every machine. */
export function rng(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export const languageOf = (path) => (/\.py$/.test(path) ? "python" : /\.(ts|tsx|js|jsx|mjs|cjs)$/.test(path) ? "javascript" : null);

function shuffle(rows, random) {
  const out = [...rows];
  for (let i = out.length - 1; i > 0; i--) {
    const j = Math.floor(random() * (i + 1));
    [out[i], out[j]] = [out[j], out[i]];
  }
  return out;
}

/** Quartile buckets by lines, then round-robin over buckets in shuffled order, respecting the
 *  per-repository cap, until `n` files are taken. */
export function stratified(rows, n, random, perRepo = PER_REPO) {
  const sorted = [...rows].sort((a, b) => a.lines - b.lines);
  const buckets = [0, 1, 2, 3].map((q) => shuffle(sorted.slice(Math.floor((q * sorted.length) / 4), Math.floor(((q + 1) * sorted.length) / 4)), random));
  const taken = [];
  const perRepoCount = new Map();
  for (let round = 0; taken.length < n && buckets.some((b) => b.length); round++) {
    const bucket = buckets[round % 4];
    while (bucket.length) {
      const row = bucket.shift();
      if ((perRepoCount.get(row.repo) ?? 0) >= perRepo) continue;
      perRepoCount.set(row.repo, (perRepoCount.get(row.repo) ?? 0) + 1);
      taken.push({ ...row, quartile: (round % 4) + 1 });
      break;
    }
  }
  return taken;
}

export function sample(outcomes) {
  const eligible = outcomes
    .filter((r) => r.score !== "" && Number(r.lines) >= 60 && Number(r.lines) <= 600 && languageOf(r.path))
    .map((r) => ({ repo: r.repo, sha: r.sha, path: r.path, score: Number(r.score), lines: Number(r.lines), language: languageOf(r.path) }));
  const random = rng(SEED);
  return ["javascript", "python"].flatMap((lang) => stratified(eligible.filter((r) => r.language === lang), PER_LANGUAGE, random));
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const rows = sample(parseCsv(readFileSync(new URL("../validity-study/outcomes.csv", import.meta.url), "utf8")));
  writeFileSync("sample.csv", formatCsv(rows.map((r, i) => ({ id: `f${String(i + 1).padStart(3, "0")}`, ...r }))));
  console.log(`${rows.length} files`, Object.groupBy(rows, (r) => r.language).python?.length, "python");
}
