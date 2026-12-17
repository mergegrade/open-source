// AI slop check 1b, step 0 (development; plan Doc "AI slop 검사 1b 사전 등록·검증 계획").
// Runs the index detector (analyzer src/clone-index.mjs, src/new-clones-1b.mjs) over the ok PRs of
// check 1's runs 1 and 2 and their planted copies, for every candidate parameter set. These PRs and
// labels are development data: values chosen here are fixed in the preregistration and judged only
// on run 3's fresh sample. Sources stay in temporary clones; code excerpts for labelling go to
// slop1b-dev-excerpts.jsonl, which is not committed.
//   node slop1b-dev.mjs prs [workers]   → slop1b-dev-prs.csv, slop1b-dev-blocks.csv, slop1b-dev-seeded.csv
import { spawn } from "node:child_process";
import { appendFileSync, existsSync, mkdtempSync, readFileSync, realpathSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { appendCsv, checkoutPaths, countTokens, git, openRepo, parseCsv, prCommits } from "./slop1-run.mjs";
import { firstFunction, renamed } from "./slop1-later.mjs";

const HERE = dirname(fileURLToPath(import.meta.url));
const ANALYZER = resolve(process.env.ANALYZER ?? join(HERE, "../../mergegrade-analyzer"));
const load = async (p) => import(pathToFileURL(join(ANALYZER, p)).href);
const { isSource, MAX_FILE_BYTES } = await load("src/paths.mjs");
const { addedLines, THRESHOLD_SETS, isStandalone } = await load("src/new-clones.mjs");
const { createIndex, addFingerprints, removeFile, fingerprintStream, tokenStream, familyOf, indexSize } = await load("src/clone-index.mjs");
const { findCopies } = await load("src/new-clones-1b.mjs");

export const COMBOS = [{ k: 25, w: 4 }, { k: 25, w: 8 }, { k: 50, w: 4 }, { k: 50, w: 8 }];
export const SHARES = [0.5, 0.7];
const NEVER = { share: 0.5, minFiles: Infinity };
const combo = (c) => `k${c.k}w${c.w}`;
const OUT = (f) => join(HERE, f);

const PR_KEYS = ["run", "repo", "pr", "kind", "head", "base", "status", "changed", "index_files", "ms_cold_fetch", "ms_cold_tokenize", "ms_update", "update_files", "ms_head_fetch", ...COMBOS.flatMap((c) => [`ms_${combo(c)}`, `fp_${combo(c)}`]), "error"];
const BLOCK_KEYS = ["run", "repo", "pr", "kind", "head", "combo", "set", "clone_kind", "path", "start", "end", "other_path", "other_start", "other_end", "tokens", "conv50", "conv70"];
const SEED_KEYS = ["run", "repo", "pr", "variant", "target", "origin", "combo", "set", "found", "conv50", "conv70", "error"];

/** Indexed: source files of a family, not standalone, within the analyzer's size limit. */
const indexed = (p) => isSource(p) && familyOf(p) && !isStandalone(p);

/** Contents of many files at one commit through one `git cat-file --batch`. */
export function readBlobs(dir, commit, paths) {
  return new Promise((done, fail) => {
    const proc = spawn("git", ["cat-file", "--batch"], { cwd: dir });
    const chunks = [];
    proc.stdout.on("data", (c) => chunks.push(c));
    proc.on("error", fail);
    proc.on("close", () => {
      const buf = Buffer.concat(chunks), out = new Map();
      let at = 0;
      for (const p of paths) {
        const nl = buf.indexOf(10, at);
        const header = buf.subarray(at, nl).toString();
        at = nl + 1;
        const size = Number(header.split(" ")[2]);
        if (!/ blob \d+$/.test(header)) continue;
        if (size <= MAX_FILE_BYTES) out.set(p, buf.subarray(at, at + size).toString("utf8"));
        at += size + 1;
      }
      done(out);
    });
    proc.stdin.end(paths.map((p) => `${commit}:${p}`).join("\n") + "\n");
  });
}

/** Tokens of each file once, for all parameter sets. */
function streams(files) {
  const out = new Map();
  for (const [p, code] of files) {
    try { out.set(p, { family: familyOf(p), stream: tokenStream(code, familyOf(p)) }); } catch { /* a file jscpd cannot tokenize is left out, as jscpd does */ }
  }
  return out;
}

function putAll(indexes, tokenized) {
  for (const [p, { family, stream }] of tokenized) {
    for (const [, index] of indexes) {
      const fp = fingerprintStream(p, family, stream, index.params);
      if (fp) addFingerprints(index, fp);
      else removeFile(index, p);
    }
  }
}

/** Cold build: depth-1 fetch of the base with contents, every indexed file tokenized and indexed. */
async function coldIndexes(dir, base) {
  const url = (await git(dir, ["remote", "get-url", "origin"])).trim();
  const root = realpathSync(mkdtempSync(join(tmpdir(), "slop1b-")));
  try {
    const t0 = Date.now();
    await git(root, ["init", "-q"]);
    await git(root, ["fetch", "-q", "--depth=1", url, base]);
    const paths = (await git(root, ["ls-tree", "-r", "-z", "--name-only", base])).split("\0").filter((p) => p && indexed(p));
    const files = await readBlobs(root, base, paths);
    const msFetch = Date.now() - t0;
    const t1 = Date.now();
    const tokenized = streams(files);
    const indexes = new Map(COMBOS.map((c) => [combo(c), createIndex(c)]));
    putAll(indexes, tokenized);
    return { indexes, msFetch, msTokenize: Date.now() - t1, files: tokenized.size };
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
}

/** Update from one base to the next: changed files fetched (blobless clone, one batch) and re-indexed. */
async function updateIndexes(dir, indexes, from, to) {
  const t0 = Date.now();
  const changed = (await git(dir, ["diff", "--name-only", "--no-renames", from, to])).split("\n").filter((p) => p && indexed(p));
  const present = new Set((await git(dir, ["ls-tree", "-r", "-z", "--name-only", to])).split("\0"));
  const keep = changed.filter((p) => present.has(p));
  const wt = await checkoutPaths(dir, to, keep);
  const files = new Map(keep.map((p) => [p, readFileSync(join(wt, p), "utf8")]).filter(([, c]) => Buffer.byteLength(c) <= MAX_FILE_BYTES));
  for (const p of changed) if (!files.has(p)) for (const [, index] of indexes) removeFile(index, p);
  putAll(indexes, streams(files));
  return { ms: Date.now() - t0, files: changed.length };
}

/** The PR's changed files at its head and the lines it added. */
async function headSide(dir, base, head) {
  const t0 = Date.now();
  const added = addedLines(await git(dir, ["diff", "--no-color", "-U0", "-M", "--no-ext-diff", base, head]));
  const present = new Set((await git(dir, ["ls-tree", "-r", "-z", "--name-only", head])).split("\0"));
  const changed = [...added.keys()].filter((p) => isSource(p) && familyOf(p) && present.has(p));
  const wt = await checkoutPaths(dir, head, changed);
  const headFiles = new Map(changed.map((p) => [p, readFileSync(join(wt, p), "utf8")]));
  const removed = (await git(dir, ["diff", "--name-only", "--no-renames", "--diff-filter=D", base, head])).split("\n").filter(Boolean);
  return { added, headFiles, removed, ms: Date.now() - t0 };
}

/** Blocks for every parameter set and threshold set, with convention counts at both shares. */
function detectAll(indexes, headFiles, added, removed) {
  const result = [], ms = {};
  for (const c of COMBOS) {
    const t0 = Date.now();
    for (const [set, threshold] of Object.entries(THRESHOLD_SETS)) {
      const [a, b] = SHARES.map((share) => findCopies({ base: indexes.get(combo(c)), headFiles, removed, added, threshold, convention: { ...NEVER, share }, limit: Infinity }).clones);
      a.forEach((blk, i) => result.push({ combo: combo(c), set, blk, conv50: blk.conventionFiles, conv70: b[i]?.conventionFiles }));
    }
    ms[combo(c)] = Date.now() - t0;
  }
  return { result, ms };
}

function excerpt(text, s, e) {
  const lines = text.split("\n");
  return lines.slice(Math.max(0, s - 4), e + 3).map((l, i) => `${Math.max(1, s - 3) + i}: ${l}`).join("\n");
}

async function seededFor(dir, pr, seeds, indexes, side) {
  for (const s of seeds) {
    try {
      const fam = s.target.endsWith(".py") ? "py" : "js";
      const originText = await git(dir, ["show", `${pr.head}:${s.origin}`]);
      const fn = firstFunction(originText, fam, s.run === "2" ? { minLines: 10, minTokens: 100, count: countTokens } : {});
      if (!fn) throw new Error("planted function not found again");
      const targetText = side.headFiles.get(s.target) ?? (await git(dir, ["show", `${pr.head}:${s.target}`]));
      const body = s.variant === "exact" ? fn.text : renamed(fn);
      const start = Number(s.planted_start), end = Number(s.planted_end);
      const headFiles = new Map(side.headFiles).set(s.target, `${targetText.replace(/\n?$/, "\n")}\n${body}\n`);
      const added = new Map(side.added);
      added.set(s.target, new Set([...(added.get(s.target) ?? []), ...Array.from({ length: end - start + 1 }, (_, i) => start + i)]));
      for (const { combo: cb, set, blk, conv50, conv70 } of detectAll(indexes, headFiles, added, side.removed).result.filter((r) => r.blk.path === s.target && r.blk.lines[1] >= start && r.blk.lines[0] <= end && r.blk.other.path === s.origin)) {
        appendCsv(OUT("slop1b-dev-seeded.csv"), { ...s, combo: cb, set, found: 1, conv50, conv70 }, SEED_KEYS);
        void blk;
      }
      appendCsv(OUT("slop1b-dev-seeded.csv"), { ...s, combo: "done", set: "", found: "" }, SEED_KEYS);
    } catch (err) {
      appendCsv(OUT("slop1b-dev-seeded.csv"), { ...s, combo: "error", error: String(err.message ?? err).split("\n")[0].slice(0, 200) }, SEED_KEYS);
    }
  }
}

async function repoPass(repo, prs, seeds) {
  const dir = await openRepo(repo);
  try {
    for (const p of prs) await prCommits(dir, p.pr);
    const when = async (c) => Number((await git(dir, ["show", "-s", "--format=%ct", c])).trim());
    for (const p of prs) p.t = await when(p.base);
    prs.sort((a, b) => a.t - b.t);
    let indexes = null, prev = null, cold = null;
    for (const p of prs) {
      const row = { run: p.run, repo, pr: p.pr, kind: p.kind, head: p.head, base: p.base };
      try {
        if (!indexes) {
          cold = await coldIndexes(dir, p.base);
          indexes = cold.indexes;
          Object.assign(row, { ms_cold_fetch: cold.msFetch, ms_cold_tokenize: cold.msTokenize, index_files: cold.files });
        } else if (prev !== p.base) {
          const u = await updateIndexes(dir, indexes, prev, p.base);
          Object.assign(row, { ms_update: u.ms, update_files: u.files });
        }
        prev = p.base;
        const side = await headSide(dir, p.base, p.head);
        const { result, ms } = detectAll(indexes, side.headFiles, side.added, side.removed);
        Object.assign(row, { status: "ok", changed: side.headFiles.size, ms_head_fetch: side.ms });
        for (const c of COMBOS) Object.assign(row, { [`ms_${combo(c)}`]: ms[combo(c)], [`fp_${combo(c)}`]: indexSize(indexes.get(combo(c))).fingerprints });
        const shown = new Set();
        for (const { combo: cb, set, blk, conv50, conv70 } of result) {
          appendCsv(OUT("slop1b-dev-blocks.csv"), { run: p.run, repo, pr: p.pr, kind: p.kind, head: p.head, combo: cb, set, clone_kind: blk.kind, path: blk.path, start: blk.lines[0], end: blk.lines[1], other_path: blk.other.path, other_start: blk.other.lines[0], other_end: blk.other.lines[1], tokens: blk.tokens, conv50, conv70 }, BLOCK_KEYS);
          const id = `${repo}#${p.pr}:${blk.path}:${blk.lines.join("-")}:${blk.other.path}:${blk.other.lines.join("-")}`;
          if (shown.has(id)) continue;
          shown.add(id);
          const otherText = side.headFiles.get(blk.other.path) ?? (await git(dir, ["show", `${blk.kind === "within_pr" ? p.head : p.base}:${blk.other.path}`]).catch(() => ""));
          appendFileSync(OUT("slop1b-dev-excerpts.jsonl"), JSON.stringify({ id, run: p.run, repo, pr: p.pr, head: p.head, clone_kind: blk.kind, path: blk.path, lines: blk.lines, other_path: blk.other.path, other_lines: blk.other.lines, added: excerpt(side.headFiles.get(blk.path) ?? "", ...blk.lines), other: excerpt(otherText, ...blk.other.lines) }) + "\n");
        }
        await seededFor(dir, p, seeds.filter((s) => s.pr === p.pr), indexes, side);
      } catch (err) {
        Object.assign(row, { status: "error", error: String(err.message ?? err).split("\n")[0].slice(0, 200) });
      }
      appendCsv(OUT("slop1b-dev-prs.csv"), row, PR_KEYS);
      console.log(repo, p.pr, row.status, row.ms_cold_fetch ?? row.ms_update ?? "", row.ms_k25w4 ?? "");
    }
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
}

async function prsStep(workers = 3) {
  const read = (f) => (existsSync(OUT(f)) ? parseCsv(readFileSync(OUT(f), "utf8")) : []);
  const done = new Set(read("slop1b-dev-prs.csv").map((r) => r.repo));
  const byRepo = new Map();
  for (const [run, f] of [["1", "slop1-prs.csv"], ["2", "slop2-prs.csv"]]) {
    for (const r of read(f)) if (r.status === "ok" && !done.has(r.repo) && (!process.env.ONLY || r.repo === process.env.ONLY)) byRepo.set(r.repo, [...(byRepo.get(r.repo) ?? []), { ...r, run }]);
  }
  const seeds = [["1", "slop1-seeded.csv"], ["2", "slop2-seeded.csv"]].flatMap(([run, f]) => read(f).filter((s) => s.status === "ok").map((s) => ({ ...s, run })));
  const queue = [...byRepo.entries()];
  async function worker() {
    for (let next = queue.shift(); next; next = queue.shift()) {
      const [repo, prs] = next;
      try {
        await repoPass(repo, prs, seeds.filter((s) => s.repo === repo));
      } catch (err) {
        for (const p of prs) appendCsv(OUT("slop1b-dev-prs.csv"), { run: p.run, repo, pr: p.pr, kind: p.kind, status: "error", error: String(err.message ?? err).split("\n")[0].slice(0, 200) }, PR_KEYS);
      }
    }
  }
  await Promise.all(Array.from({ length: Number(workers) }, worker));
}

const cmd = resolve(process.argv[1] ?? "") === fileURLToPath(import.meta.url) ? process.argv[2] : undefined;
if (cmd === "prs") await prsStep(process.argv[3]);
else if (cmd) throw new Error(`unknown step ${cmd}`);
