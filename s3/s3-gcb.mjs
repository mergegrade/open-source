// S3 stage B, the frozen checks on GoodCodeBench's TypeScript and JavaScript patches
// (PREREGISTRATION-S3.md and S3-AMENDMENT-1.md). Descriptive.
//
//   node s3-gcb.mjs <goodcodebench-data>   → s3-gcb.csv (task, patch, approved, u1, u2, mixed, status)
//
// Each task's public repository is fetched at its starting commit and removed after. When it cannot
// be, rule M alone is read from the files on this Mac and u1 and u2 stay empty.
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { cpSync, existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { gunzipSync } from "node:zlib";
import { beforeTexts, checkout, DATA, diffOf, fetchCommits, git, openRepo } from "./s3-run.mjs";

const { NOT_TEXT, runChecks } = await import("./s3-checks.mjs");
const ANALYZER = join(import.meta.dirname, "../../analyzer-deploy");
const { isSource } = await import(join(ANALYZER, "src/paths.mjs"));
const { isTestFile } = await import(join(ANALYZER, "src/tests.mjs"));
const source = process.argv[2];

execFileSync("node", [join(import.meta.dirname, "s3-run.mjs"), "frozen"]); // throws before the freeze
const runs = gunzipSync(readFileSync(join(source, "gate1_1269_runs.jsonl.gz"))).toString().split("\n").filter(Boolean).map((l) => JSON.parse(l)).filter((r) => ["TypeScript", "JavaScript"].includes(r.language) && r.candidate_patch);
const dir = join(DATA, "work", "gcb");
const rows = [];

/** The starting commit with the patch on top, as a commit of its own. */
function patched(sha, patch) {
  git(dir, "read-tree", sha);
  const file = `${dir}-patch`;
  writeFileSync(file, patch.endsWith("\n") ? patch : `${patch}\n`);
  git(dir, "apply", "--cached", "--whitespace=nowarn", file);
  rmSync(file);
  const tree = git(dir, "write-tree").trim();
  return git(dir, "-c", "user.name=s3", "-c", "user.email=s3@localhost", "commit-tree", tree, "-p", sha, "-m", "patch").trim();
}

/** A repository made of the task's files on this Mac only. */
function localOnly(task) {
  rmSync(dir, { recursive: true, force: true });
  mkdirSync(dir, { recursive: true });
  cpSync(join(source, "before", task), dir, { recursive: true });
  git(dir, "init", "-q");
  git(dir, "add", "-A", "-f");
  git(dir, "-c", "user.name=s3", "-c", "user.email=s3@localhost", "commit", "-q", "-m", "start");
  return git(dir, "rev-parse", "HEAD").trim();
}

for (const [task, list] of Map.groupBy(runs, (r) => r.task_id)) {
  let start = list[0].start_sha, whole = true;
  try {
    openRepo(list[0].repo, dir);
    fetchCommits(dir, start);
  } catch {
    whole = false;
    start = existsSync(join(source, "before", task)) ? localOnly(task) : null;
  }
  for (const r of list) {
    const row = { task, patch: createHash("sha256").update(r.candidate_patch).digest("hex").slice(0, 16), approved: Number(r.resolved_3of3), u1: "", u2: "", mixed: "", status: "ok" };
    try {
      const head = patched(start, r.candidate_patch);
      const changes = diffOf(dir, start, head);
      const { tree, tracked } = checkout(dir, head, NOT_TEXT);
      const found = runChecks({ dir: tree, tracked, changes, before: beforeTexts(dir, start, changes), isSource, isTest: isTestFile });
      const count = (rule) => found.filter((f) => f.rule === rule).length;
      Object.assign(row, whole ? { u1: count("U1"), u2: count("U2") } : {}, { mixed: count("M"), status: whole ? "ok" : "files_only" });
    } catch (err) {
      row.status = "error";
      console.log(task, row.patch, String(err.stderr || err.message).slice(0, 200));
    }
    rows.push(row);
  }
  console.log(task, list.length, whole);
  for (const d of [dir, `${dir}-tree`]) rmSync(d, { recursive: true, force: true });
}
const columns = ["task", "patch", "approved", "u1", "u2", "mixed", "status"];
writeFileSync(join(import.meta.dirname, "s3-gcb.csv"), [columns, ...rows.map((r) => columns.map((c) => r[c]))].map((r) => r.join(",")).join("\n") + "\n");
