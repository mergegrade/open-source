// V2c step 1 (V2C-PREREGISTRATION.md): every public TypeScript, JavaScript or Python repository with
// 2,000 stars or more pushed since 2026-11-01, minus the ones earlier experiments used, in a seeded
// order. Run once; the list is committed before any mining.
//   node v2c-repos.mjs   → v2c-repos.csv, v2c-repos-log.json (counts and the query time)
import { execFileSync } from "node:child_process";
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { formatCsv, parseCsv } from "../validity-study/csv.mjs";
import { rng } from "./sample.mjs";

export const SEED = 20261221;
const LANGUAGES = ["TypeScript", "JavaScript", "Python"];
const MIN_STARS = 2000;
const PUSHED = "2026-11-01";
const LEFT_OUT = /awesome|tutorial|course|example|docs|interview/i;
const USED_FILES = ["c3-sample.csv", "c3-sample-r2.csv", "c3-sample-r3.csv", "m-prs.csv", "m-prs-a1.csv", "m-prs-a1-old.csv"];
const SEARCH_LIMIT = 1000; // GitHub returns at most this many results per query

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

export function shuffled(rows, random) {
  const out = [...rows];
  for (let i = out.length - 1; i > 0; i--) {
    const j = Math.floor(random() * (i + 1));
    [out[i], out[j]] = [out[j], out[i]];
  }
  return out;
}

/** Why a found repository is left out, or "" when it stays. The words are looked for in the
 *  repository's own name, not its owner's. */
export function reasonOut(repo, used) {
  if (used.has(repo.full_name.toLowerCase())) return "used before";
  if (LEFT_OUT.test(repo.full_name.split("/")[1])) return "name";
  if (repo.fork || repo.archived || repo.private) return "fork, archived or private";
  return "";
}

async function search(q, page) {
  for (let attempt = 1; ; attempt++) {
    await sleep(2200); // 30 searches a minute
    try {
      const out = JSON.parse(execFileSync("gh", ["api", "-X", "GET", "search/repositories", "-f", `q=${q}`, "-f", "sort=stars", "-f", "order=desc", "-F", "per_page=100", "-F", `page=${page}`], { encoding: "utf8", maxBuffer: 64 << 20, stdio: ["ignore", "pipe", "ignore"] }));
      if (!out.incomplete_results) return out;
    } catch {
      // a rate limit or a server error: wait and ask again
    }
    if (attempt >= 6) throw new Error(`search failed: ${q} page ${page}`);
    await sleep(15000 * attempt);
  }
}

/** Every repository of one language with stars in [low, high], halving the range above the limit. */
async function collect(language, low, high) {
  const q = `language:${language} stars:${low}..${high} pushed:>=${PUSHED} archived:false is:public`;
  const first = await search(q, 1);
  if (first.total_count > SEARCH_LIMIT && high > low) {
    const mid = Math.floor(Math.sqrt(low * high));
    return [...(await collect(language, low, mid)), ...(await collect(language, mid + 1, high))];
  }
  const items = [...first.items];
  for (let page = 2; items.length < first.total_count && page <= 10; page++) {
    const next = (await search(q, page)).items;
    if (!next.length) break;
    items.push(...next);
  }
  console.log(`${language} ${low}..${high}: ${items.length} of ${first.total_count}`);
  return items;
}

/** The used repositories, lower case, with today's name of each one that was renamed. */
function usedRepos() {
  const names = new Set(readFileSync("../validity-study/repos.txt", "utf8").split("\n").map((l) => l.replace(/#.*/, "").trim()).filter(Boolean));
  for (const f of USED_FILES) if (existsSync(f)) for (const r of parseCsv(readFileSync(f, "utf8"))) names.add(r.repo);
  const out = new Set();
  let unknown = 0;
  for (const n of names) {
    out.add(n.toLowerCase());
    try {
      out.add(execFileSync("gh", ["api", `repos/${n}`, "-q", ".full_name"], { encoding: "utf8", stdio: ["ignore", "pipe", "ignore"] }).trim().toLowerCase());
    } catch {
      unknown++;
    }
  }
  return { used: out, listed: names.size, unknown };
}

if (import.meta.url === `file://${process.argv[1]}`) {
  if (existsSync("v2c-repos.csv")) throw new Error("v2c-repos.csv exists: the search runs once");
  const at = new Date().toISOString();
  const { used, listed, unknown } = usedRepos();
  console.log(`${listed} repositories used before (${unknown} could not be looked up)`);
  const found = new Map();
  for (const l of LANGUAGES) for (const r of await collect(l, MIN_STARS, 1000000)) found.set(r.id, r);
  const out = {};
  // Sorted by id first, so the seeded order does not depend on the order the search returned.
  const kept = [...found.values()].sort((a, b) => a.id - b.id).filter((r) => {
    const why = reasonOut(r, used);
    if (why) out[why] = (out[why] ?? 0) + 1;
    return !why;
  });
  const rows = shuffled(kept, rng(SEED)).map((r, i) => ({ order: i + 1, repo: r.full_name, language: r.language, stars: r.stargazers_count, pushed_at: r.pushed_at, default_branch: r.default_branch, size_kb: r.size }));
  writeFileSync("v2c-repos.csv", formatCsv(rows));
  const log = { searched_at: at, found: found.size, left_out: out, kept: rows.length, used_before: listed, used_before_not_found: unknown };
  writeFileSync("v2c-repos-log.json", `${JSON.stringify(log, null, 1)}\n`);
  console.log(JSON.stringify(log));
}
