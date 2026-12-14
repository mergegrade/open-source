// H17 step 1 runs (h17-preregistration.md). Sources stay in temporary clones; only ids, paths, line numbers
// and counts are written here. Every step is resumable.
//   node h17-run.mjs prs [workers]     the 1,050 C3 PRs → h17-prs.csv, h17-blocks.csv
//   node h17-run.mjs review-list       one block per flagged PR, at most 150, seeded → h17-review-todo.csv
//   node h17-run.mjs prompt <out.md>   the Aside reading prompt (GitHub links only, no source text)
//   node h17-run.mjs analyze           the decision numbers from h17-review.csv (+ h17-review-cloud.csv)
import { execFile } from "node:child_process";
import { appendFileSync, existsSync, mkdirSync, mkdtempSync, readFileSync, realpathSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { promisify } from "node:util";
import { parseCsv } from "./c-run.mjs";
import { shuffled } from "./m-run.mjs";
import { findDuplicates, isGeneratedPath, parseHunks } from "./h17-dup.mjs";
import { isSource } from "./move-detect.mjs";

export const SEED = 20261221;
export const SAMPLES = ["c3-sample.csv", "c3-sample-r2.csv", "c3-sample-r3.csv"];
export const MAX_REPO_SOURCE_FILES = 3000;
export const MAX_CHANGED_SOURCE_FILES = 300; // the move run's limit
export const REVIEW_MAX = 150;
export const OVERLAP = 40;
export const THRESHOLD = 0.05;
const run = promisify(execFile);
const roundOf = (file) => file.match(/-(r\d+)\.csv$/)?.[1] ?? "r1";

const csvCell = (v) => (/[",\n]/.test(String(v ?? "")) ? `"${String(v).replaceAll('"', '""')}"` : String(v ?? ""));
function appendCsv(file, row, keys) {
  if (!existsSync(file)) writeFileSync(file, keys.join(",") + "\n");
  appendFileSync(file, keys.map((k) => csvCell(row[k])).join(",") + "\n");
}
const readCsv = (f) => (existsSync(f) ? parseCsv(readFileSync(f, "utf8")) : []);
async function git(cwd, args) {
  const { stdout } = await run("git", ["--literal-pathspecs", ...args], { cwd, encoding: "utf8", maxBuffer: 1024 * 1024 * 1024 });
  return stdout;
}

const PR_KEYS = ["round", "group", "repo", "pr", "head", "base", "status", "repo_source_files", "changed_source_files", "added_tokens_src", "added_tokens_test", "blocks_src", "blocks_test", "ms", "error"];
const BLOCK_KEYS = ["round", "repo", "pr", "head", "base", "kind", "path", "head_start", "head_end", "tokens", "base_path", "base_start", "base_end", "copies"];

/** Read every listed base file from a worktree checkout (one batched blob fetch). */
async function baseFiles(dir, wt, base, paths) {
  rmSync(wt, { recursive: true, force: true });
  mkdirSync(wt);
  const list = join(dir, "h17-paths");
  writeFileSync(list, paths.join("\0"));
  await git(dir, [`--work-tree=${wt}`, "checkout", "-f", base, `--pathspec-from-file=${list}`, "--pathspec-file-nul"]);
  return paths.map((p) => ({ path: p, lines: existsSync(join(wt, p)) ? readFileSync(join(wt, p), "utf8").split("\n") : [] }));
}

async function onePr(dir, s) {
  const row = { round: s.round, group: s.group, repo: s.repo, pr: s.pr, head: s.head, base: s.base };
  await git(dir, ["fetch", "-q", "--filter=blob:none", "--depth=1", "origin", s.base, s.head]);
  const all = (await git(dir, ["ls-tree", "-r", "-z", "--name-only", s.base])).split("\0").filter((p) => p && isSource(p) && !isGeneratedPath(p));
  row.repo_source_files = all.length;
  if (all.length > MAX_REPO_SOURCE_FILES) return { row: { ...row, status: "repo_too_large" }, blocks: [] };
  const changed = (await git(dir, ["diff", "--name-only", "-M", s.base, s.head])).split("\n").filter((p) => p && isSource(p));
  row.changed_source_files = changed.length;
  if (changed.length > MAX_CHANGED_SOURCE_FILES) return { row: { ...row, status: "too_large" }, blocks: [] };
  const diff = parseHunks(await git(dir, ["diff", "--no-color", "-U0", "-M", "--no-ext-diff", s.base, s.head]));
  const hasAdded = diff.some((f) => f.hunks.some((h) => h.added.length));
  const base = hasAdded && all.length ? await baseFiles(dir, join(dir, "wt"), s.base, all) : [];
  const r = findDuplicates(diff, base);
  const count = (kind) => r.blocks.filter((b) => b.kind === kind).length;
  return {
    row: { ...row, status: "ok", added_tokens_src: r.addedTokens.src, added_tokens_test: r.addedTokens.test, blocks_src: count("src"), blocks_test: count("test") },
    blocks: r.blocks.map((b) => ({ round: s.round, repo: s.repo, pr: s.pr, head: s.head, base: s.base, kind: b.kind, path: b.path, head_start: b.headStart, head_end: b.headEnd, tokens: b.tokens, base_path: b.basePath, base_start: b.baseStart, base_end: b.baseEnd, copies: b.copies })),
  };
}

async function oneRepo(repo, prs) {
  const dir = realpathSync(mkdtempSync(join(tmpdir(), "h17-")));
  try {
    await git(dir, ["init", "-q"]);
    await git(dir, ["remote", "add", "origin", `https://github.com/${repo}`]);
    for (const s of prs) {
      const started = Date.now();
      let out;
      try {
        out = await onePr(dir, s);
      } catch (err) {
        out = { row: { round: s.round, group: s.group, repo: s.repo, pr: s.pr, head: s.head, base: s.base, status: "error", error: String(err.message).split("\n")[0].slice(0, 200) }, blocks: [] };
      }
      for (const b of out.blocks) appendCsv("h17-blocks.csv", b, BLOCK_KEYS);
      appendCsv("h17-prs.csv", { ...out.row, ms: Date.now() - started }, PR_KEYS);
      console.log(s.round, s.repo, s.pr, out.row.status, out.row.blocks_src ?? "");
    }
  } finally {
    // A background git process can still be writing into .git; a leftover temp dir is harmless.
    try {
      rmSync(dir, { recursive: true, force: true, maxRetries: 5, retryDelay: 500 });
    } catch (err) {
      console.error(`left ${dir}: ${err.code}`);
    }
  }
}

async function prs(workers) {
  const done = new Set(readCsv("h17-prs.csv").map((r) => `${r.repo}#${r.pr}`));
  const sample = SAMPLES.flatMap((f) => parseCsv(readFileSync(f, "utf8")).map((r) => ({ ...r, round: roundOf(f) })));
  const byRepo = new Map();
  for (const s of sample) {
    if (done.has(`${s.repo}#${s.pr}`)) continue;
    if (!byRepo.has(s.repo)) byRepo.set(s.repo, []);
    byRepo.get(s.repo).push(s);
  }
  const queue = [...byRepo];
  await Promise.all(Array.from({ length: workers }, async () => {
    while (queue.length) {
      const [repo, list] = queue.shift();
      await oneRepo(repo, list);
    }
  }));
}

/** One block per flagged PR (its largest, earliest on ties), PRs in seeded order, at most REVIEW_MAX. */
export function reviewList(blocks) {
  const best = new Map();
  for (const b of blocks.filter((x) => x.kind === "src")) {
    const k = `${b.repo}#${b.pr}`;
    const cur = best.get(k);
    if (!cur || Number(b.tokens) > Number(cur.tokens)) best.set(k, b);
  }
  const sorted = [...best.values()].sort((a, b) => `${a.repo}#${a.pr}`.localeCompare(`${b.repo}#${b.pr}`));
  return shuffled(sorted, SEED).slice(0, REVIEW_MAX).map((b, i) => ({ n: i + 1, overlap: i < OVERLAP, ...b }));
}

function writeReviewList() {
  const rows = reviewList(readCsv("h17-blocks.csv"));
  const keys = ["n", "overlap", ...BLOCK_KEYS];
  writeFileSync("h17-review-todo.csv", [keys.join(","), ...rows.map((r) => keys.map((k) => csvCell(r[k])).join(","))].join("\n") + "\n");
  console.log(`${rows.length} blocks to read (${rows.filter((r) => r.overlap).length} also read by the cloud)`);
}

const link = (repo, sha, path, a, b) => `https://github.com/${repo}/blob/${sha}/${path.split("/").map(encodeURIComponent).join("/")}#L${a}-L${b}`;

function prompt(out) {
  const rows = readCsv("h17-review-todo.csv");
  const items = rows.map((r) => [
    `${r.n}. **${r.repo}** PR #${r.pr} (https://github.com/${r.repo}/pull/${r.pr})`,
    `   - Added block: \`${r.path}\` lines ${r.head_start}–${r.head_end} (${r.tokens} tokens): ${link(r.repo, r.head, r.path, r.head_start, r.head_end)}`,
    `   - Existing copy before the PR: \`${r.base_path}\` lines ${r.base_start}–${r.base_end}${Number(r.copies) > 1 ? ` (${r.copies} files hold a copy; this one holds the most)` : ""}: ${link(r.repo, r.base, r.base_path, r.base_start, r.base_end)}`,
  ].join("\n"));
  writeFileSync(out, `${readFileSync("h17-prompt-head.md", "utf8").trim()}\n\n**Blocks**\n\n${items.join("\n\n")}\n`);
  console.log(`${rows.length} blocks → ${out}`);
}

/** Wilson 95% interval of k out of n. */
export function wilson(k, n) {
  if (!n) return [0, 0];
  const z = 1.96;
  const p = k / n;
  const d = 1 + (z * z) / n;
  const c = (p + (z * z) / (2 * n)) / d;
  const h = (z * Math.sqrt((p * (1 - p)) / n + (z * z) / (4 * n * n))) / d;
  return [c - h, c + h];
}

/** The decision numbers (h17-preregistration.md, "Decision"). */
export function decide(prRows, review, cloud) {
  const ok = prRows.filter((r) => r.status === "ok");
  const flagged = ok.filter((r) => Number(r.blocks_src) > 0).length;
  const rate = flagged / ok.length;
  const call = review.filter((r) => r.verdict === "call").length;
  const precision = review.length ? call / review.length : 0;
  const both = cloud.map((c) => [c, review.find((r) => r.n === c.n)]).filter(([, r]) => r);
  const agree = both.filter(([c, r]) => (c.verdict === "call") === (r.verdict === "call")).length;
  const agreement = both.length ? agree / both.length : null;
  const cloudCall = both.filter(([c]) => c.verdict === "call").length / (both.length || 1);
  const asideCallOnOverlap = both.filter(([, r]) => r.verdict === "call").length / (both.length || 1);
  const stable = agreement === null || agreement >= 0.85;
  // Unstable reading: decide on the lower precision of the two readers over the overlap.
  const usedPrecision = stable ? precision : Math.min(precision, cloudCall, asideCallOnOverlap);
  return { prs_ok: ok.length, flagged, rate, rate_ci: wilson(flagged, ok.length), reviewed: review.length, call, precision, precision_ci: wilson(call, review.length), extract: review.filter((r) => r.verdict === "extract").length, overlap: both.length, agreement, stable, product: rate * usedPrecision, keepHint: rate * usedPrecision >= THRESHOLD };
}

function analyze() {
  console.log(JSON.stringify(decide(readCsv("h17-prs.csv"), readCsv("h17-review.csv"), readCsv("h17-review-cloud.csv")), null, 2));
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const [step, arg] = process.argv.slice(2);
  if (step === "prs") await prs(Number(arg ?? 6));
  else if (step === "review-list") writeReviewList();
  else if (step === "prompt") prompt(arg);
  else if (step === "analyze") analyze();
  else throw new Error("usage: node h17-run.mjs prs [workers] | review-list | prompt <out.md> | analyze");
}
