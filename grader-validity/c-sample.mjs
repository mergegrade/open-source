// C3 sample (C-PREREGISTRATION.md): 100 merged PRs per language group from starred, recently
// pushed public repositories, with each PR's head, merge base and changed paths. Uses the GitHub
// CLI's REST access (`gh api`), so run it where gh is signed in.
//   node c-sample.mjs <analyzer-dir>      → c3-sample.csv and c3-paths.jsonl
//   C_ROUND=r2 node c-sample.mjs <dir>     → c3-sample-r2.csv and c3-paths-r2.jsonl (amendment 3:
//                                           seed 20261218, every repository of round 1 left out)
//   C_ROUND=r3 node c-sample.mjs <dir>     → c3-sample-r3.csv and c3-paths-r3.jsonl (M amendment 1:
//                                           seed 20261220, 150 per group, rounds 1 and 2 left out)
import { execFileSync } from "node:child_process";
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";

export const GROUPS = ["TypeScript", "JavaScript", "Python"];
export const ROUND = process.env.C_ROUND ? `-${process.env.C_ROUND}` : "";
const SEEDS = { "": 20261217, "-r2": 20261218, "-r3": 20261220 };
export const SEED = SEEDS[ROUND];
const PER_GROUP = ROUND === "-r3" ? 150 : 100;
const PER_REPO = 4;
const CUTOFF = "2026-12-12T00:00:00Z";
/** A later round leaves out every repository an earlier round sampled, so its PRs are new. */
const reposOf = (file) => (existsSync(file) ? readFileSync(file, "utf8").trim().split("\n").slice(1).map((l) => l.split(",")[2]) : []);
const EARLIER = { "": [], "-r2": ["c3-sample.csv"], "-r3": ["c3-sample.csv", "c3-sample-r2.csv"] };
const EXCLUDED_REPOS = new Set(["vitejs/vite", ...EARLIER[ROUND].flatMap(reposOf)]);

/** mulberry32: a small seeded generator, so the shuffle is the same on every machine. */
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

/** Fisher–Yates with the seeded generator. */
export function shuffle(items, seed) {
  const out = [...items];
  const next = rng(seed);
  for (let i = out.length - 1; i > 0; i--) {
    const j = Math.floor(next() * (i + 1));
    [out[i], out[j]] = [out[j], out[i]];
  }
  return out;
}

const gh = (path) => JSON.parse(execFileSync("gh", ["api", "-H", "Accept: application/vnd.github+json", path], { encoding: "utf8", maxBuffer: 64 * 1024 * 1024 }));

/** Every changed path of a PR (100 per page, GitHub's 3,000 cap). */
function changedPaths(repo, pr) {
  const out = [];
  for (let page = 1; page <= 30; page++) {
    const files = gh(`repos/${repo}/pulls/${pr}/files?per_page=100&page=${page}`);
    out.push(...files.filter((f) => f.status !== "removed").map((f) => f.filename));
    if (files.length < 100) break;
  }
  return out;
}

/** The repository's most recent merged, non-bot PRs before the cutoff that the check starts from. */
function samplePrs(repo, startsFrom) {
  const picked = [];
  for (let page = 1; page <= 5 && picked.length < PER_REPO; page++) {
    const prs = gh(`repos/${repo}/pulls?state=closed&sort=updated&direction=desc&per_page=100&page=${page}`);
    const merged = prs.filter((p) => p.merged_at && p.merged_at < CUTOFF && p.user?.type !== "Bot").sort((a, b) => b.merged_at.localeCompare(a.merged_at));
    for (const p of merged) {
      if (picked.length >= PER_REPO) break;
      const detail = gh(`repos/${repo}/pulls/${p.number}`);
      if (detail.changed_files > 300) continue;
      const paths = changedPaths(repo, p.number);
      if (!paths.some(startsFrom)) continue;
      const mergeBase = gh(`repos/${repo}/compare/${detail.base.sha}...${detail.head.sha}`).merge_base_commit.sha;
      picked.push({ repo, pr: p.number, head: detail.head.sha, base: mergeBase, mergedAt: p.merged_at, paths });
    }
    if (prs.length < 100) break;
  }
  return picked;
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const analyzer = process.argv[2];
  if (!analyzer) throw new Error("usage: node c-sample.mjs <analyzer-dir>");
  const { isGraphFile } = await import(join(analyzer, "src/import-resolve.mjs"));
  const { isSource } = await import(join(analyzer, "src/paths.mjs"));
  const startsFrom = (p) => isGraphFile(p) && isSource(p);
  const rows = [];
  for (const group of GROUPS) {
    const q = encodeURIComponent(`language:${group} stars:>=1000 pushed:>=2026-11-01 archived:false fork:false`);
    const repos = gh(`search/repositories?q=${q}&sort=stars&order=desc&per_page=100`).items.map((r) => ({ name: r.full_name, size: r.size }));
    const order = shuffle(repos, SEED).filter((r) => !r.name.toLowerCase().startsWith("mergegrade/") && !EXCLUDED_REPOS.has(r.name));
    let count = 0;
    for (const r of order) {
      if (count >= PER_GROUP) break;
      let prs = [];
      try {
        prs = samplePrs(r.name, startsFrom).slice(0, PER_GROUP - count);
      } catch (err) {
        console.error(`${r.name}: ${String(err.message).split("\n")[0]}`);
      }
      for (const p of prs) rows.push({ group, sizeKb: r.size, ...p });
      count += prs.length;
      console.log(`${group} ${count}/${PER_GROUP} after ${r.name}`);
    }
  }
  const header = "group,order,repo,pr,head,base,merged_at,size_kb,paths";
  const csv = rows.map((r, i) => [r.group, i + 1, r.repo, r.pr, r.head, r.base, r.mergedAt, r.sizeKb, r.paths.length].join(","));
  writeFileSync(`c3-sample${ROUND}.csv`, [header, ...csv].join("\n") + "\n");
  writeFileSync(`c3-paths${ROUND}.jsonl`, rows.map((r) => JSON.stringify({ repo: r.repo, pr: r.pr, paths: r.paths })).join("\n") + "\n");
  console.log(`${rows.length} PRs`);
}
