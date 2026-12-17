// AI slop check 1c, step 1 (SLOP1C-PREREGISTRATION.md): checks A (1b index lookup) and B (check 1,
// jscpd) on the evaluation targets, at the commented commit against the PR's fork point. Sources stay
// in temporary clones; only repo names, PR numbers, paths, line numbers and counts are written.
//   node slop1c-run.mjs [workers]   reads slop1c-targets.csv → slop1c-run-targets.csv, slop1c-run-blocks.csv
// ANALYZER: a mergegrade-analyzer checkout at 2a6d0d4 (it holds 1b frozen and check 1 Amendment 2's
// new-clones.mjs, unchanged since 0a67900). Resumable by target key.
import { execFile } from "node:child_process";
import { existsSync, mkdtempSync, readFileSync, realpathSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { appendCsv, checkoutPaths, forkPoint, git, openRepo, parseCsv } from "./slop1-run.mjs";

const HERE = dirname(fileURLToPath(import.meta.url));
const ANALYZER = resolve(process.env.ANALYZER ?? join(HERE, "../../mergegrade-analyzer"));
const load = async (p) => import(pathToFileURL(join(ANALYZER, p)).href);
const { isSource, MAX_FILE_BYTES } = await load("src/paths.mjs");
const { addedLines, findNewClones, THRESHOLD_SETS, isStandalone } = await load("src/new-clones.mjs");
const { createIndex, addFingerprints, removeFile, fingerprintStream, tokenStream, familyOf } = await load("src/clone-index.mjs");
const { findCopies } = await load("src/new-clones-1b.mjs");

/** Check A as frozen after 1b step 0. */
export const A_PARAMS = { k: 25, w: 4 };
export const A_CONVENTION = { share: 0.5, minFiles: 2 };
export const COCHANGE_DAYS = 365;
const OUT = (f) => join(HERE, f);
const SUFFIX = process.env.RUN_SUFFIX ?? "";
const TARGET_KEYS = ["key", "role", "repo", "pr", "head", "head_source", "base", "status", "changed", "index_files", "ms_a_index", "ms_a", "ms_b_fetch", "ms_b", "error"];
const BLOCK_KEYS = ["key", "role", "repo", "pr", "check", "set", "rank", "clone_kind", "path", "start", "end", "other_path", "other_start", "other_end", "skipped", "conv_files", "cochange_any", "cochange_both", "cochange_from"];

const indexed = (p) => isSource(p) && familyOf(p) && !isStandalone(p);
const short = (err) => String(err?.message ?? err).split("\n")[0].slice(0, 200);

/** Contents of many files at one commit through one `git cat-file --batch`. */
function readBlobs(dir, commit, paths) {
  return new Promise((done, fail) => {
    const proc = execFile("git", ["cat-file", "--batch"], { cwd: dir, encoding: "buffer", maxBuffer: 4 * 1024 ** 3 }, (err, stdout) => {
      if (err) return fail(err);
      const out = new Map();
      let at = 0;
      for (const p of paths) {
        const nl = stdout.indexOf(10, at);
        const header = stdout.subarray(at, nl).toString();
        at = nl + 1;
        if (!/ blob \d+$/.test(header)) continue;
        const size = Number(header.split(" ")[2]);
        if (size <= MAX_FILE_BYTES) out.set(p, stdout.subarray(at, at + size).toString("utf8"));
        at += size + 1;
      }
      done(out);
    });
    proc.stdin.end(paths.map((p) => `${commit}:${p}`).join("\n") + "\n");
  });
}

/** A depth-1 fetch of one commit with contents, in its own temp repo. */
async function shallow(dir, commit) {
  const url = (await git(dir, ["remote", "get-url", "origin"])).trim();
  const root = realpathSync(mkdtempSync(join(tmpdir(), "slop1c-")));
  await git(root, ["init", "-q"]);
  await git(root, ["fetch", "-q", "--depth=1", url, commit]);
  return root;
}

/** Check A's base index: every indexed file of the base. */
async function baseIndex(dir, base) {
  const root = await shallow(dir, base);
  try {
    const paths = (await git(root, ["ls-tree", "-r", "-z", "--name-only", base])).split("\0").filter((p) => p && indexed(p));
    const files = await readBlobs(root, base, paths);
    const index = createIndex(A_PARAMS);
    for (const [p, code] of files) {
      try {
        const fp = fingerprintStream(p, familyOf(p), tokenStream(code, familyOf(p)), index.params);
        if (fp) addFingerprints(index, fp);
      } catch { /* a file the tokenizer cannot read is left out, as jscpd does */ }
    }
    return { index, files: files.size };
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
}

/** The commit to check: the commented commit, else the PR's current head. */
async function headOf(dir, t) {
  await git(dir, ["fetch", "-q", "--filter=blob:none", "origin", `refs/pull/${t.pr}/head:refs/pr/${t.pr}`]).catch(() => {});
  if (t.commit) {
    try {
      await git(dir, ["fetch", "-q", "--filter=blob:none", "origin", t.commit]);
      return { head: t.commit, source: "commented" };
    } catch { /* force-pushed away and no longer served: fall through */ }
    if (t.role === "pos") return { head: "", source: "unfetchable" };
  }
  const head = (await git(dir, ["rev-parse", `refs/pr/${t.pr}`])).trim();
  return { head, source: "pr_head" };
}

/** Of the commits in the year before the base that touched either file, how many touched both. */
async function cochange(dir, base, a, b) {
  if (a === b) return {};
  const t = Number((await git(dir, ["show", "-s", "--format=%ct", base])).trim());
  const from = new Date((t - COCHANGE_DAYS * 86400) * 1000).toISOString().slice(0, 10);
  const log = await git(dir, ["log", "--format=@%H", "--name-only", `--since=${from}`, base, "--", a, b]);
  let any = 0, both = 0;
  for (const chunk of log.split("@").slice(1)) {
    const files = new Set(chunk.split("\n").slice(1).filter(Boolean));
    any += 1;
    if (files.has(a) && files.has(b)) both += 1;
  }
  return { cochange_any: any, cochange_both: both, cochange_from: from };
}

async function checkTarget(dir, t) {
  const row = { key: t.key, role: t.role, repo: t.repo, pr: t.pr };
  const { head, source } = await headOf(dir, t);
  Object.assign(row, { head, head_source: source });
  if (!head) return { row: { ...row, status: "unfetchable" }, blocks: [] };
  const base = await forkPoint(dir, head).catch(async () => {
    // No common ancestor since the shallow boundary: fetch the default branch's full history (no blobs) and retry.
    await git(dir, ["fetch", "-q", "--filter=blob:none", "--unshallow", "origin"]);
    return forkPoint(dir, head);
  });
  row.base = base;
  const added = addedLines(await git(dir, ["diff", "--no-color", "-U0", "-M", "--no-ext-diff", base, head]));
  const present = new Set((await git(dir, ["ls-tree", "-r", "-z", "--name-only", head])).split("\0"));
  const changed = [...added.keys()].filter((p) => isSource(p) && present.has(p));
  const removed = (await git(dir, ["diff", "--name-only", "--no-renames", "--diff-filter=D", base, head])).split("\n").filter(Boolean);
  row.changed = changed.length;
  const blocks = [];
  // A: index of the base, lookup of the PR's changed files at the head.
  let t0 = Date.now();
  const { index, files } = await baseIndex(dir, base);
  row.index_files = files;
  row.ms_a_index = Date.now() - t0;
  const wt = await checkoutPaths(dir, head, changed.filter((p) => familyOf(p)));
  const headFiles = new Map(changed.filter((p) => familyOf(p)).map((p) => [p, readFileSync(join(wt, p), "utf8")]));
  t0 = Date.now();
  for (const [set, threshold] of Object.entries(THRESHOLD_SETS)) {
    const r = findCopies({ base: index, headFiles, removed, added, threshold, convention: A_CONVENTION });
    r.clones.forEach((c, i) => blocks.push({ check: "A", set, rank: i + 1, c, skipped: 0 }));
    r.skipped.forEach((c) => blocks.push({ check: "A", set, rank: "", c, skipped: 1 }));
  }
  row.ms_a = Date.now() - t0;
  // B: jscpd over the whole head tree (depth-1 fetch), clones touching added lines.
  t0 = Date.now();
  const root = await shallow(dir, head);
  try {
    const all = (await git(root, ["ls-tree", "-r", "-z", "--name-only", head])).split("\0").filter((p) => p && isSource(p));
    const full = await checkoutPaths(root, head, all);
    row.ms_b_fetch = Date.now() - t0;
    t0 = Date.now();
    for (const [set, threshold] of Object.entries(THRESHOLD_SETS)) {
      const r = await findNewClones(full, added, threshold);
      r.clones.forEach((c, i) => blocks.push({ check: "B", set, rank: i + 1, c, skipped: 0 }));
    }
    row.ms_b = Date.now() - t0;
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
  for (const b of blocks) Object.assign(b, await cochange(dir, base, b.c.path, b.c.other.path).catch(() => ({})));
  return { row: { ...row, status: "ok" }, blocks };
}

async function repoPass(repo, targets) {
  const dir = await openRepo(repo);
  try {
    for (const t of targets) {
      let out;
      try {
        out = await checkTarget(dir, t);
      } catch (err) {
        out = { row: { key: t.key, role: t.role, repo, pr: t.pr, status: "error", error: short(err) }, blocks: [] };
      }
      for (const b of out.blocks) {
        const c = b.c;
        appendCsv(OUT(`slop1c-run${SUFFIX}-blocks.csv`), { key: t.key, role: t.role, repo, pr: t.pr, check: b.check, set: b.set, rank: b.rank, clone_kind: c.kind, path: c.path, start: c.lines[0], end: c.lines[1], other_path: c.other.path, other_start: c.other.lines[0], other_end: c.other.lines[1], skipped: b.skipped, conv_files: c.conventionFiles ?? "", cochange_any: b.cochange_any ?? "", cochange_both: b.cochange_both ?? "", cochange_from: b.cochange_from ?? "" }, BLOCK_KEYS);
      }
      appendCsv(OUT(`slop1c-run${SUFFIX}-targets.csv`), out.row, TARGET_KEYS);
      console.log(repo, t.pr, t.role, out.row.status, out.row.head_source ?? "", out.row.ms_a ?? "", out.row.ms_b ?? "", out.row.error ?? "");
    }
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
}

/** SHARD=i/n runs only the repositories of shard i, so several processes can share the cores. */
function shardOf(repo, spec = process.env.SHARD) {
  const n = Number(spec.split("/")[1]);
  let h = 0;
  for (const ch of repo) h = (h * 31 + ch.charCodeAt(0)) >>> 0;
  return `${h % n}/${n}`;
}

async function main(workers = 3) {
  const read = (f) => (existsSync(OUT(f)) ? parseCsv(readFileSync(OUT(f), "utf8")) : []);
  const done = new Set(read(`slop1c-run${SUFFIX}-targets.csv`).filter((r) => !(process.env.RETRY && r.status === "error")).map((r) => r.key));
  const byRepo = new Map();
  for (const t of read(process.env.TARGETS ?? "slop1c-targets.csv")) {
    if (done.has(t.key) || (process.env.ONLY && !process.env.ONLY.split(",").includes(t.repo))) continue;
    if (process.env.SKIP && process.env.SKIP.split(",").includes(t.repo)) continue;
    if (process.env.SHARD && shardOf(t.repo) !== process.env.SHARD) continue;
    if (process.env.KEYSHARD && shardOf(t.key, process.env.KEYSHARD) !== process.env.KEYSHARD) continue;
    byRepo.set(t.repo, [...(byRepo.get(t.repo) ?? []), t]);
  }
  // LIMIT=n: take only the first n targets, so a shell loop can restart node between them (jscpd's
  // in-process store grows across runs on big repositories).
  let budget = Number(process.env.LIMIT ?? Infinity);
  for (const [repo, ts] of byRepo) {
    if (budget <= 0) byRepo.delete(repo);
    else if (ts.length > budget) byRepo.set(repo, ts.slice(0, budget));
    budget -= ts.length;
  }
  if (!byRepo.size) console.log("nothing left");
  const queue = [...byRepo.entries()];
  async function worker() {
    for (let next = queue.shift(); next; next = queue.shift()) {
      const [repo, targets] = next;
      try {
        await repoPass(repo, targets);
      } catch (err) {
        for (const t of targets) appendCsv(OUT(`slop1c-run${SUFFIX}-targets.csv`), { key: t.key, role: t.role, repo, pr: t.pr, status: "error", error: short(err) }, TARGET_KEYS);
      }
    }
  }
  await Promise.all(Array.from({ length: Number(workers) }, worker));
}

if (resolve(process.argv[1] ?? "") === fileURLToPath(import.meta.url)) await main(process.argv[2]);
