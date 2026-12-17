// AI slop check 1 validation (SLOP1-PREREGISTRATION.md). Sources stay in temporary clones; only repo
// names, PR numbers, paths, line numbers and counts are written here. Steps are resumable.
//   node slop1-run.mjs sample            → slop1-sample.csv (50 repos: 1 merged + 1 closed agent PR, 2 human PRs)
//   node slop1-run.mjs prs [workers]     → slop1-prs.csv, slop1-clones.csv (both threshold sets)
//   node slop1-run.mjs seeded            → slop1-seeded.csv (30 planted copies, exact and renamed)
//   node slop1-run.mjs review-list       → slop1-review.csv (items to label, seeded order, at most 150)
//   node slop1-run.mjs analyze           → slop1-results.md, slop1-results.json
// ANALYZER points at a mergegrade-analyzer checkout (default ../../mergegrade-analyzer).
// SLOP_RUN=2 runs Amendment 2 (fresh sample, slop2-* files, depth-1 fetch timing, sized planted functions).
import { execFile } from "node:child_process";
import { createRequire } from "node:module";
import { appendFileSync, existsSync, mkdirSync, mkdtempSync, readFileSync, realpathSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { promisify } from "node:util";

const HERE = dirname(fileURLToPath(import.meta.url));
const ANALYZER = resolve(process.env.ANALYZER ?? join(HERE, "../../mergegrade-analyzer"));
const { isSource } = await import(pathToFileURL(join(ANALYZER, "src/paths.mjs")).href);
const { addedLines, findNewClones, THRESHOLD_SETS, isStandalone } = await import(pathToFileURL(join(ANALYZER, "src/new-clones.mjs")).href);
const analyzerRequire = createRequire(join(ANALYZER, "package.json"));
const { tokenize } = analyzerRequire("@jscpd/tokenizer");
const { mild } = analyzerRequire("@jscpd/core");

export const RUN = process.env.SLOP_RUN === "2" ? 2 : 1;

export const SEED = RUN === 2 ? 20261217 : 20261216;
export const REPOS = { js: 30, py: 20 };
export const WINDOW = { from: "2025-01-01", to: "2026-03-31" };
export const MAX_NEIGHBOURS = 2000;
export const MAX_CHANGED = 300;
export const REVIEW_MAX = 150;
export const SEEDED = 30;
const BOT = /\[bot\]|bot@|dependabot|renovate|github-actions|copilot|codex|devin|cursor|claude|jules|openhands|sweep/i;
const run = promisify(execFile);

// ---------- small helpers ----------
export function mulberry32(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
export function shuffled(items, seed) {
  const rnd = mulberry32(seed);
  const out = [...items];
  for (let i = out.length - 1; i > 0; i--) {
    const j = Math.floor(rnd() * (i + 1));
    [out[i], out[j]] = [out[j], out[i]];
  }
  return out;
}
export function parseCsv(text) {
  const rows = [];
  let row = [], cell = "", q = false;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (q) {
      if (ch === '"' && text[i + 1] === '"') { cell += '"'; i++; } else if (ch === '"') q = false; else cell += ch;
    } else if (ch === '"') q = true;
    else if (ch === ",") { row.push(cell); cell = ""; }
    else if (ch === "\n") { row.push(cell); rows.push(row); row = []; cell = ""; }
    else if (ch !== "\r") cell += ch;
  }
  if (cell || row.length) { row.push(cell); rows.push(row); }
  const [head, ...rest] = rows;
  return rest.filter((r) => r.length > 1 || r[0]).map((r) => Object.fromEntries(head.map((k, i) => [k, r[i] ?? ""])));
}
const csvCell = (v) => (/[",\n]/.test(String(v ?? "")) ? `"${String(v).replaceAll('"', '""')}"` : String(v ?? ""));
export function appendCsv(file, row, keys) {
  if (!existsSync(file)) writeFileSync(file, keys.join(",") + "\n");
  appendFileSync(file, keys.map((k) => csvCell(row[k])).join(",") + "\n");
}
/** Run 2 writes slop2-* files; the AIDev candidate list is shared. */
const out = (f) => join(HERE, RUN === 2 ? f.replace(/^slop1-(?!agent-candidates)/, "slop2-") : f);
export const readCsv = (f) => (existsSync(out(f)) ? parseCsv(readFileSync(out(f), "utf8")) : []);
/** jscpd's token count of a piece of code, as the detector counts (mild mode). */
export const countTokens = (code, fam) => tokenize(code, fam === "py" ? "python" : "tsx").filter((t) => mild(t)).length;
export async function git(cwd, args, timeout = 600_000) {
  const { stdout } = await run("git", ["--literal-pathspecs", ...args], { cwd, encoding: "utf8", maxBuffer: 1024 * 1024 * 1024, timeout });
  return stdout;
}
export const family = (p) => (/\.py$/.test(p) ? "py" : /\.(ts|tsx|js|jsx|mjs|cjs)$/.test(p) ? "js" : null);

/** A blobless clone of the default branch's history in the window, in a temp dir. */
export async function openRepo(repo) {
  const dir = realpathSync(mkdtempSync(join(tmpdir(), "slop1-")));
  await git(dir, ["init", "-q"]);
  await git(dir, ["remote", "add", "origin", `https://github.com/${repo}`]);
  const sym = await git(dir, ["ls-remote", "--symref", "origin", "HEAD"]);
  const branch = /ref: refs\/heads\/(\S+)\s+HEAD/.exec(sym)?.[1];
  if (!branch) throw new Error("no default branch");
  await git(dir, ["fetch", "-q", "--filter=blob:none", "--shallow-since=2024-10-01", "origin", `refs/heads/${branch}:refs/remotes/origin/main`]);
  return dir;
}

// ---------- sample ----------
/** Human PR numbers merged into the default branch in the window, from first-parent subjects. */
export function humanPrs(log, agentNumbers) {
  const found = [];
  for (const line of log.split("\n")) {
    const [date, author, email, ...rest] = line.split("\t");
    const subject = rest.join("\t");
    if (!date || date < WINDOW.from || date > `${WINDOW.to}T99`) continue;
    if (BOT.test(author) || BOT.test(email)) continue;
    const m = /\(#(\d+)\)\s*$/.exec(subject) ?? /^Merge pull request #(\d+)/.exec(subject);
    if (!m || agentNumbers.has(Number(m[1]))) continue;
    found.push(Number(m[1]));
  }
  return [...new Set(found)].sort((a, b) => a - b);
}

async function sample() {
  if (existsSync(out("slop1-sample.csv"))) throw new Error("slop1-sample.csv exists: the sample is drawn once");
  const cand = parseCsv(readFileSync(out("slop1-agent-candidates.csv"), "utf8"));
  const byRepo = new Map();
  for (const c of cand) {
    const r = byRepo.get(c.repo) ?? { repo: c.repo, group: c.group, prs: [] };
    r.prs.push({ pr: Number(c.pr), agent: c.agent, merged: c.merged === "1" });
    byRepo.set(c.repo, r);
  }
  const keys = ["repo", "group", "pr", "kind", "agent"];
  // Amendment 2: run 2 leaves out run 1's repositories.
  const used = RUN === 2 ? new Set(parseCsv(readFileSync(join(HERE, "slop1-sample.csv"), "utf8")).map((r) => r.repo)) : new Set();
  const need = { ...REPOS };
  for (const [i, r] of shuffled([...byRepo.values()].sort((a, b) => a.repo.localeCompare(b.repo)), SEED).entries()) {
    if (need.js + need.py === 0) break;
    if (!need[r.group] || used.has(r.repo)) continue;
    let dir;
    try {
      dir = await openRepo(r.repo);
      const log = await git(dir, ["log", "--first-parent", "--format=%cI\t%an\t%ae\t%s", "origin/main"]);
      const humans = humanPrs(log, new Set(r.prs.map((p) => p.pr)));
      if (humans.length < 2) { console.log(i, r.repo, "skip: humans", humans.length); continue; }
      const rnd = SEED + i;
      const merged = shuffled(r.prs.filter((p) => p.merged), rnd)[0];
      const closed = shuffled(r.prs.filter((p) => !p.merged), rnd + 1)[0];
      const [h1, h2] = shuffled(humans, rnd + 2);
      appendCsv(out("slop1-sample.csv"), { repo: r.repo, group: r.group, pr: merged.pr, kind: "agent_merged", agent: merged.agent }, keys);
      appendCsv(out("slop1-sample.csv"), { repo: r.repo, group: r.group, pr: closed.pr, kind: "agent_closed", agent: closed.agent }, keys);
      appendCsv(out("slop1-sample.csv"), { repo: r.repo, group: r.group, pr: h1, kind: "human", agent: "" }, keys);
      appendCsv(out("slop1-sample.csv"), { repo: r.repo, group: r.group, pr: h2, kind: "human", agent: "" }, keys);
      need[r.group]--;
      console.log(i, r.repo, "ok", need);
    } catch (err) {
      console.log(i, r.repo, "skip:", String(err.message ?? err).split("\n")[0]);
    } finally {
      if (dir) rmSync(dir, { recursive: true, force: true });
    }
  }
}

// ---------- detector over one PR ----------
/** Path similarity for picking neighbours: length of the shared directory prefix. */
export function closeness(path, changed) {
  const parts = path.split("/");
  let best = 0;
  for (const c of changed) {
    const cp = c.split("/");
    let n = 0;
    while (n < parts.length - 1 && n < cp.length - 1 && parts[n] === cp[n]) n++;
    best = Math.max(best, n);
  }
  return best;
}
export function pickFiles(all, changed) {
  const set = new Set(changed);
  const rest = all.filter((p) => !set.has(p)).sort((a, b) => closeness(b, changed) - closeness(a, changed) || a.localeCompare(b));
  const room = Math.max(0, MAX_NEIGHBOURS - changed.length);
  return { files: [...changed, ...rest.slice(0, room)], truncated: rest.length > room };
}

export async function checkoutPaths(dir, commit, paths) {
  const wt = join(dir, "wt");
  rmSync(wt, { recursive: true, force: true });
  mkdirSync(wt);
  const list = join(dir, "paths");
  writeFileSync(list, paths.join("\0"));
  if (paths.length) await git(dir, [`--work-tree=${wt}`, "checkout", "-f", commit, `--pathspec-from-file=${list}`, "--pathspec-file-nul"]);
  return wt;
}

/** Head and base of one PR, from GitHub's refs/pull/N/head and its merge base with the default branch. */
export async function prCommits(dir, pr) {
  await git(dir, ["fetch", "-q", "--filter=blob:none", "--shallow-since=2024-10-01", "origin", `refs/pull/${pr}/head:refs/pr/${pr}`]);
  const head = (await git(dir, ["rev-parse", `refs/pr/${pr}`])).trim();
  return { head, base: await forkPoint(dir, head) };
}

/** Amendment 1: where the PR branched off. A merged PR's head is already in the default branch, so
 *  the merge base with the branch tip is the head itself. Take the oldest first-parent commit of the
 *  default branch that contains the head, and the merge base with its first parent. A PR that was not
 *  merged with a merge commit is not in that chain, and the plain merge base is its fork point. */
export async function forkPoint(dir, head) {
  const chain = (await git(dir, ["rev-list", "--first-parent", "origin/main"])).split("\n").filter(Boolean).reverse();
  const contains = async (c) => run("git", ["merge-base", "--is-ancestor", head, c], { cwd: dir }).then(() => true, () => false);
  if (!(await contains(chain[chain.length - 1]))) return (await git(dir, ["merge-base", head, "origin/main"])).trim();
  let lo = 0, hi = chain.length - 1;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (await contains(chain[mid])) hi = mid; else lo = mid + 1;
  }
  if (chain[lo] === head) return (await git(dir, ["rev-parse", `${head}^1`])).trim();
  return (await git(dir, ["merge-base", head, `${chain[lo]}^1`])).trim();
}

export async function detectPr(dir, head, base, extra) {
  const diffText = await git(dir, ["diff", "--no-color", "-U0", "-M", "--no-ext-diff", base, head]);
  const added = addedLines(diffText);
  if (extra) for (const [p, lines] of extra.added) added.set(p, new Set([...(added.get(p) ?? []), ...lines]));
  const changedAll = [...added.keys()].filter((p) => isSource(p));
  const fam = changedAll.map(family).find(Boolean) ?? null;
  const changed = changedAll.filter((p) => family(p));
  const tree = (await git(dir, ["ls-tree", "-r", "-z", "--name-only", head])).split("\0").filter((p) => p && isSource(p) && family(p));
  const fams = new Set(changed.map(family));
  const all = tree.filter((p) => fams.has(family(p)));
  const { files, truncated } = pickFiles(all, changed.filter((p) => all.includes(p)));
  const started = Date.now();
  const full = RUN === 2 ? await fullCheckout(dir, head, files) : null;
  const wt = full ? full.wt : await checkoutPaths(dir, head, files);
  const msFetch = Date.now() - started;
  try {
    if (extra) extra.write(wt);
    const result = {}, msSets = {};
    for (const [name, t] of Object.entries(THRESHOLD_SETS)) {
      const t0 = Date.now();
      result[name] = await findNewClones(wt, added, t);
      msSets[name] = Date.now() - t0;
    }
    return { fam, changed: changed.length, family_files: all.length, truncated, result, ms: Date.now() - started, msFetch, msSets };
  } finally {
    if (full) rmSync(full.root, { recursive: true, force: true });
  }
}

/** Amendment 2: the files as the product would get them, a depth-1 fetch of the head with contents. */
async function fullCheckout(dir, head, files) {
  const url = (await git(dir, ["remote", "get-url", "origin"])).trim();
  const root = realpathSync(mkdtempSync(join(tmpdir(), "slop2-full-")));
  await git(root, ["init", "-q"]);
  await git(root, ["fetch", "-q", "--depth=1", url, head]);
  const wt = await checkoutPaths(root, head, files);
  return { root, wt };
}

const PR_KEYS = ["repo", "group", "pr", "kind", "agent", "head", "base", "status", "changed_source", "family_files", "truncated", "added_lines", "t100", "t50", "ms", ...(RUN === 2 ? ["ms_fetch", "ms_t100", "ms_t50"] : []), "error"];
const CLONE_KEYS = ["repo", "pr", "kind", "head", "set", "clone_kind", "path", "start", "end", "other_path", "other_start", "other_end"];

async function prs(workers = 4) {
  const sample = readCsv("slop1-sample.csv");
  const done = new Set(readCsv("slop1-prs.csv").map((r) => `${r.repo}#${r.pr}`));
  const byRepo = new Map();
  for (const s of sample) if (!done.has(`${s.repo}#${s.pr}`)) byRepo.set(s.repo, [...(byRepo.get(s.repo) ?? []), s]);
  const queue = [...byRepo.entries()];
  async function worker() {
    for (let next = queue.shift(); next; next = queue.shift()) {
      const [repo, list] = next;
      let dir;
      try {
        dir = await openRepo(repo);
      } catch (err) {
        for (const s of list) appendCsv(out("slop1-prs.csv"), { ...s, status: "error", error: String(err.message).split("\n")[0] }, PR_KEYS);
        continue;
      }
      for (const s of list) {
        const row = { ...s };
        try {
          const { head, base } = await prCommits(dir, s.pr);
          Object.assign(row, { head, base });
          const r = await detectPr(dir, head, base);
          Object.assign(row, { status: r.changed > MAX_CHANGED ? "too_large" : r.changed ? "ok" : "no_source", changed_source: r.changed, family_files: r.family_files, truncated: r.truncated ? 1 : 0, ms: r.ms, ms_fetch: r.msFetch, ms_t100: r.msSets?.t100, ms_t50: r.msSets?.t50 });
          const addedCount = (await git(dir, ["diff", "--numstat", base, head])).split("\n").filter(Boolean).map((l) => l.split("\t")).filter(([, , p]) => p && isSource(p) && family(p)).reduce((s, [a]) => s + (Number(a) || 0), 0);
          row.added_lines = addedCount;
          for (const [set, res] of Object.entries(r.result)) {
            row[set] = res.total;
            if (row.status !== "ok") continue;
            for (const c of res.clones) appendCsv(out("slop1-clones.csv"), { repo, pr: s.pr, kind: s.kind, head, set, clone_kind: c.kind, path: c.path, start: c.lines[0], end: c.lines[1], other_path: c.other.path, other_start: c.other.lines[0], other_end: c.other.lines[1] }, CLONE_KEYS);
          }
        } catch (err) {
          Object.assign(row, { status: "error", error: String(err.message ?? err).split("\n")[0].slice(0, 200) });
        }
        appendCsv(out("slop1-prs.csv"), row, PR_KEYS);
        console.log(repo, s.pr, row.status, row.t100 ?? "", row.t50 ?? "", row.ms ?? "");
      }
      rmSync(dir, { recursive: true, force: true });
    }
  }
  await Promise.all(Array.from({ length: Number(workers) }, worker));
}

// Steps run only when this file is the entry point, so other scripts can import its helpers.
const cmd = resolve(process.argv[1] ?? "") === fileURLToPath(import.meta.url) ? process.argv[2] : undefined;
if (cmd === "sample") await sample();
else if (cmd === "prs") await prs(process.argv[3]);
else if (cmd) {
  const mod = await import(pathToFileURL(join(HERE, "slop1-later.mjs")).href);
  await mod.main(cmd, { readCsv, appendCsv, out, git, openRepo, prCommits, detectPr, shuffled, SEED, SEEDED, REVIEW_MAX, isSource, family, HERE, RUN, isStandalone, countTokens });
}
