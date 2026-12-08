// Step 10: G3, real defects as before/after pairs (PREREGISTRATION.md, "G2 and G3"). From the G1
// fallback pairs (labels-issue.csv, fix linked to a defect-labelled issue): the defective version
// is the pull request's diff; the clean version is that diff with the fix's correction applied to
// the lines the pull request added. Kept only when the fix there changes only lines the pull
// request wrote (not moved), applies with exact context at the pull request's merge, changes at
// most 30 lines, the result parses no worse, and the diff has 20-400 changed source lines.
// Writes g3-pairs.jsonl and g3-drops.csv.
//   GITHUB_TOKEN=$(gh auth token) node 10-g3-build.mjs
import { spawnSync } from "node:child_process";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { readCsv, writeCsv } from "../validity-study/csv.mjs";
import { runIfMain } from "../validity-study/main.mjs";
import { applyHunks, regionHunks, regionProblem } from "./g3.mjs";
import { fileAt, issueTitle, parentOf } from "./gfetch.mjs";
import { isSource, sourceChanged, splitSets } from "./gpairs.mjs";
import { github, readLines } from "./io.mjs";
import { codeDiffers, stillParses } from "./syntax.mjs";

/** A unified diff from `before` to `after` in GitHub's patch form (hunks only, no file headers). */
export function unifiedPatch(before, after) {
  const dir = mkdtempSync(join(tmpdir(), "g3-"));
  try {
    writeFileSync(join(dir, "a"), before);
    writeFileSync(join(dir, "b"), after);
    const run = spawnSync("git", ["diff", "--no-index", "--no-color", "-U3", "a", "b"], { cwd: dir, encoding: "utf8", maxBuffer: 64 * 1024 * 1024 });
    const lines = run.stdout.split("\n");
    const first = lines.findIndex((l) => l.startsWith("@@"));
    return first < 0 ? "" : lines.slice(first).join("\n").replace(/\n$/, "");
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
}

runIfMain(import.meta.url, async () => {
  // A request that hangs is cut after 30 s and retried (the API occasionally never answers).
  const timed = async (url, init) => {
    for (let attempt = 1; ; attempt++) {
      try {
        return await fetch(url, { ...init, signal: AbortSignal.timeout(30_000) });
      } catch (err) {
        if (attempt >= 4) throw err;
      }
    }
  };
  const get = github(process.env.GITHUB_TOKEN, timed);
  const sets = splitSets(readCsv("split.csv"));
  const pool = new Map(readLines("pool.jsonl").map((p) => [`${p.repo}#${p.number}`, p]));
  const fixes = new Map(readLines("fixes.jsonl").map((f) => [f.key, f]));
  const candidates = readCsv("candidates.csv").filter((c) => /^[0-9a-f]{40}$/.test(c.fixSha));
  const sources = readCsv("labels-issue.csv").filter((r) => r.verdict === "bug");
  const pairs = [];
  const drops = [];

  for (const src of sources) {
    const set = sets.get(src.repo);
    const drop = (reason) => drops.push({ set, repo: src.repo, pr: src.pr, fixSha: src.fixSha, reason });
    const pr = pool.get(`${src.repo}#${src.pr}`);
    const fix = fixes.get(`${src.repo}@${src.fixSha}`);
    if (!pr || !fix) {
      drop("pull request or fix not cached");
      continue;
    }
    const size = sourceChanged(pr.files);
    if (size < 20 || size > 400) {
      drop(`size ${size} outside 20-400`);
      continue;
    }
    const files = [...new Set(candidates.filter((c) => c.repo === src.repo && c.pr === src.pr && c.fixSha === src.fixSha).map((c) => c.file))];
    const base = await parentOf(get, src.repo, pr.mergeSha);
    const corrected = [];
    let problem = null;
    for (const file of files) {
      const prFile = pr.files.find((f) => f.filename === file);
      const fixFile = fix.files.find((f) => f.filename === file);
      if (!prFile?.patch || !fixFile?.patch || !isSource(file)) {
        problem = "a candidate file has no patch or is not TS/JS/Python source";
        break;
      }
      const region = regionHunks(prFile.patch, fixFile.patch);
      problem = regionProblem(prFile.patch, region);
      if (problem) break;
      const head = await fileAt(get, src.repo, pr.mergeSha, file);
      if (head === null) {
        problem = "file at the merge not available";
        break;
      }
      const applied = applyHunks(head, region);
      if (applied.problem) {
        problem = applied.problem;
        break;
      }
      if (!codeDiffers(file, head, applied.text) || !stillParses(file, head, applied.text)) {
        problem = "the corrected file does not parse or changes no code";
        break;
      }
      const before = prFile.status === "added" ? "" : (await fileAt(get, src.repo, base, file)) ?? null;
      if (before === null) {
        problem = "file before the pull request not available";
        break;
      }
      corrected.push({ file, defectivePatch: unifiedPatch(before, head), cleanPatch: unifiedPatch(before, applied.text), fixChanged: region.reduce((n, h) => n + h.lines.filter((l) => /^[+-]/.test(l)).length, 0) });
    }
    if (problem) {
      drop(problem);
      continue;
    }
    const issues = src.bugIssues.split(" ").filter(Boolean);
    const titles = (await Promise.all(issues.map((n) => issueTitle(get, src.repo, n)))).filter(Boolean);
    const subject = fix.message.split("\n")[0];
    const swap = (patchFor) => pr.files.map((f) => {
      const c = corrected.find((x) => x.file === f.filename);
      return { filename: f.filename, status: f.status, patch: c ? patchFor(c) : (f.patch ?? "") };
    });
    pairs.push({
      id: `${src.repo}#${src.pr}@${src.fixSha.slice(0, 10)}`,
      set,
      repo: src.repo,
      pr: Number(src.pr),
      title: pr.title,
      body: pr.body ?? "",
      mergeSha: pr.mergeSha,
      fixSha: src.fixSha,
      fixDate: fix.date,
      files: corrected.map((c) => c.file),
      fixChanged: corrected.reduce((n, c) => n + c.fixChanged, 0),
      defect: `${titles.map((t, i) => `#${issues[i]} ${t}`).join("; ")}${titles.length ? " — " : ""}fixed by: ${subject}`,
      defective: swap((c) => c.defectivePatch),
      clean: swap((c) => c.cleanPatch),
    });
  }
  writeFileSync("g3-pairs.jsonl", pairs.map((p) => JSON.stringify(p)).join("\n") + (pairs.length ? "\n" : ""));
  writeCsv("g3-drops.csv", drops);
  const by = (set) => pairs.filter((p) => p.set === set).length;
  console.log(`g3-pairs.jsonl: ${pairs.length} pairs (test ${by("test")}, dev ${by("dev")}); dropped ${drops.length} of ${sources.length}`);
});
