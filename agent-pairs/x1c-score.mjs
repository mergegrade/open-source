// X1c step 2: score candidates with the production engine in the preregistered order (seed
// 20261209) and keep pairs by rules 6, 7 and 9 (X1C-PREREGISTRATION.md). Rule 8 (the snapshot
// passes with both versions) is checked afterwards, in the same order.
//
//   INTERNAL_TOKEN=... node x1c-score.mjs [--keep 12]
// (or the token in ~/.mergegrade-internal-token). Resumable: rows already in x1c-scores.csv are
// not scored again. Versions are read from raw.githubusercontent.com.
import { appendFileSync, existsSync, readFileSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";
import { pathToFileURL } from "node:url";
import { scoreFile } from "./harness.mjs";
import { random, shape } from "./x1.mjs";

export const SEED = 20261209;
const MIN_GAP = 10;
const PER_REPO = 3;
const HEAD = "repo,sha,path,scoreBefore,scoreAfter,gap,commentsBefore,commentsAfter,kept,reason";

export const parseCsv = (text) => {
  const [head, ...lines] = text.trim().split("\n");
  const keys = head.split(",");
  return lines.filter(Boolean).map((l) => Object.fromEntries(l.split(",").map((v, i) => [keys[i], v])));
};

/** The candidates in the preregistered scoring order (Fisher-Yates with mulberry32). */
export function scoringOrder(candidates, seed = SEED) {
  const out = [...candidates];
  const next = random(seed);
  for (let i = out.length - 1; i > 0; i--) {
    const j = Math.floor(next() * (i + 1));
    [out[i], out[j]] = [out[j], out[i]];
  }
  return out;
}

/** Rules 6, 7 and 9 for one scored candidate, given the pairs kept so far. */
export function keepDecision(row, kept) {
  if (Math.abs(row.scoreAfter - row.scoreBefore) < MIN_GAP) return "gap";
  const a = row.commentsBefore;
  const b = row.commentsAfter;
  if (Math.abs(a - b) > Math.max(5, 0.1 * Math.max(a, b))) return "comments";
  if (kept.filter((k) => k.repo === row.repo).length >= PER_REPO) return "repo cap";
  if (kept.some((k) => k.repo === row.repo && k.path === row.path)) return "same path";
  return "";
}

async function raw(repo, sha, path) {
  const res = await fetch(`https://raw.githubusercontent.com/${repo}/${sha}/${path}`);
  if (!res.ok) throw new Error(`${res.status} ${repo}@${sha.slice(0, 7)}:${path}`);
  return res.text();
}

async function scored(c, known) {
  if (known) return { repo: c.repo, sha: c.sha, path: c.path, scoreBefore: Number(known.scoreBefore), scoreAfter: Number(known.scoreAfter), commentsBefore: Number(known.commentsBefore), commentsAfter: Number(known.commentsAfter) };
  const [before, after] = [await raw(c.repo, c.parent, c.path), await raw(c.repo, c.sha, c.path)];
  return { repo: c.repo, sha: c.sha, path: c.path, scoreBefore: await scoreFile(c.path, before), scoreAfter: await scoreFile(c.path, after), commentsBefore: shape(before).comments, commentsAfter: shape(after).comments };
}

async function main(keep) {
  if (!process.env.INTERNAL_TOKEN) {
    const file = join(homedir(), ".mergegrade-internal-token");
    if (existsSync(file)) process.env.INTERNAL_TOKEN = readFileSync(file, "utf8").trim();
  }
  const out = process.env.X1C_SCORES ?? "x1c-scores.csv";
  const candidatesFile = process.env.X1C_CANDIDATES ?? "x1c-candidates.csv";
  // X1d reuses X1c scores for candidates both lists hold (X1D-PREREGISTRATION.md).
  const reuse = out !== "x1c-scores.csv" && existsSync("x1c-scores.csv") ? new Map(parseCsv(readFileSync("x1c-scores.csv", "utf8")).map((r) => [`${r.repo} ${r.sha} ${r.path}`, r])) : new Map();
  if (!existsSync(out)) writeFileSync(out, HEAD + "\n");
  const done = parseCsv(readFileSync(out, "utf8"));
  const kept = done.filter((r) => r.kept === "1");
  const seen = new Set(done.map((r) => `${r.repo} ${r.sha} ${r.path}`));
  for (const c of scoringOrder(parseCsv(readFileSync(candidatesFile, "utf8")))) {
    if (kept.length >= keep) break;
    if (seen.has(`${c.repo} ${c.sha} ${c.path}`)) continue;
    const row = await scored(c, reuse.get(`${c.repo} ${c.sha} ${c.path}`));
    const reason = keepDecision(row, kept);
    if (!reason) kept.push(row);
    const gap = (row.scoreAfter - row.scoreBefore).toFixed(1);
    appendFileSync(out, [row.repo, row.sha, row.path, row.scoreBefore, row.scoreAfter, gap, row.commentsBefore, row.commentsAfter, reason ? 0 : 1, reason].join(",") + "\n");
    console.log(`${row.repo} ${row.path}: ${row.scoreBefore} -> ${row.scoreAfter} ${reason || "KEPT"} (${kept.length}/${keep})`);
  }
  console.log(`kept ${kept.length} of ${keep}`);
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) {
  const i = process.argv.indexOf("--keep");
  main(i > 0 ? Number(process.argv[i + 1]) : 12).catch((e) => {
    console.error(e.message);
    process.exit(1);
  });
}
