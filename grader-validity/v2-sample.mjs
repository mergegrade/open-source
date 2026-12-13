// V2 step 2 (V2-PREREGISTRATION.md): draw up to 200 refactor file changes (≤ 15 per repository,
// seed 20261209) and match each, without replacement, to the nearest control file change of the
// same repository; draw the 40 refactor items for the label audit.
//   node v2-sample.mjs [--conventional]   → v2-pairs.csv, v2-audit.csv
import { readFileSync, writeFileSync } from "node:fs";
import { formatCsv, parseCsv } from "../validity-study/csv.mjs";
import { rng, SEED } from "./sample.mjs";

const MAX = 200;
const PER_REPO = 15;
const AUDIT = 40;

const relChange = (r) => Math.abs(Number(r.linesAfter) / Number(r.linesBefore) - 1);
const churn = (r) => (Number(r.added) + Number(r.deleted)) / Number(r.linesBefore);
export const distance = (a, b) => 2 * Math.abs(relChange(a) - relChange(b)) + Math.abs(churn(a) - churn(b));

function shuffle(rows, random) {
  const out = [...rows];
  for (let i = out.length - 1; i > 0; i--) {
    const j = Math.floor(random() * (i + 1));
    [out[i], out[j]] = [out[j], out[i]];
  }
  return out;
}

/** Refactor draws (per-repository cap, overall cap `max`: 200 in V2 and V2b, 400 in V2c) in a
 *  seeded order, then matched controls. */
export function pairs(rows, random, max = MAX) {
  const refactors = shuffle(rows.filter((r) => r.group === "refactor"), random);
  const perRepo = new Map();
  const drawn = [];
  for (const r of refactors) {
    if (drawn.length >= max) break;
    if ((perRepo.get(r.repo) ?? 0) >= PER_REPO) continue;
    perRepo.set(r.repo, (perRepo.get(r.repo) ?? 0) + 1);
    drawn.push(r);
  }
  const pool = new Map();
  for (const c of rows.filter((r) => r.group === "control")) pool.set(c.repo, [...(pool.get(c.repo) ?? []), c]);
  const out = [];
  for (const [i, r] of drawn.entries()) {
    const candidates = pool.get(r.repo) ?? [];
    if (!candidates.length) continue;
    let best = 0;
    for (let k = 1; k < candidates.length; k++) if (distance(r, candidates[k]) < distance(r, candidates[best])) best = k;
    const [c] = candidates.splice(best, 1);
    out.push({ pair: `p${String(i + 1).padStart(3, "0")}`, refactor: r, control: c });
  }
  return out;
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const conventional = process.argv.includes("--conventional");
  let rows = parseCsv(readFileSync("v2-candidates.csv", "utf8"));
  if (conventional) rows = rows.filter((r) => r.group === "control" || /^refactor(\(|:|!)/i.test(r.subject));
  const random = rng(SEED);
  const ps = pairs(rows, random);
  const flat = ps.flatMap((p) => [p.refactor, p.control].map((r) => ({ pair: p.pair, ...r })));
  const suffix = conventional ? "-conventional" : "";
  writeFileSync(`v2-pairs${suffix}.csv`, formatCsv(flat));
  if (!conventional) {
    const audit = shuffle(ps, rng(SEED)).slice(0, AUDIT).map((p) => ({ pair: p.pair, repo: p.refactor.repo, sha: p.refactor.sha, path: p.refactor.path, subject: p.refactor.subject, url: `https://github.com/${p.refactor.repo}/commit/${p.refactor.sha}` }));
    writeFileSync("v2-audit.csv", formatCsv(audit));
  }
  const repos = new Set(ps.map((p) => p.refactor.repo));
  console.log(`${ps.length} pairs from ${repos.size} repositories; refactor candidates ${rows.filter((r) => r.group === "refactor").length}, controls ${rows.filter((r) => r.group === "control").length}`);
}
