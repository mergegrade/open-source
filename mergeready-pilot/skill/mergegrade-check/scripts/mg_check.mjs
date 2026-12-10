#!/usr/bin/env node
// Same as mg_check.py, for images without Python: send the files changed since the task's start
// commit to the MergeGrade scoring proxy and print its answer. Usage: node mg_check.mjs [round label]
import { execFileSync, spawnSync } from "node:child_process";
import { existsSync, readFileSync, writeFileSync } from "node:fs";

const URL_ = process.env.MG_PROXY_URL ?? "http://host.docker.internal:8787/check";
const START = "/tmp/.mergegrade-start";
const git = (...args) => execFileSync("git", args, { encoding: "utf8", maxBuffer: 64 << 20 });

process.chdir(git("rev-parse", "--show-toplevel").trim());
// The first check records HEAD; the task starts clean, so that is the start commit.
if (!existsSync(START)) writeFileSync(START, git("rev-parse", "HEAD").trim());
const base = readFileSync(START, "utf8").trim();
const paths = new Set([...git("diff", "--name-only", "--diff-filter=AM", base).split("\n"), ...git("ls-files", "--others", "--exclude-standard").split("\n")].filter(Boolean));
const files = [];
for (const path of [...paths].sort()) {
  let source;
  try {
    source = readFileSync(path, "utf8");
  } catch {
    continue;
  }
  const old = spawnSync("git", ["show", `${base}:${path}`], { encoding: "utf8", maxBuffer: 64 << 20 });
  files.push({ path, source, base: old.status === 0 ? old.stdout : null });
}
const label = process.argv.slice(2).join(" ").slice(0, 80);
try {
  const res = await fetch(URL_, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ files, label }), signal: AbortSignal.timeout(600_000) });
  console.log(await res.text());
} catch (err) {
  console.log(`MergeGrade check unavailable (${err}); finish without it.`);
}
