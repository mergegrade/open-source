// H23 observational check: functions and cognitive complexity of every file version a unit names
// (H23-PREREGISTRATION.md).
//   ANALYZER=../../mergegrade-analyzer node h23-measure.mjs CLONES_DIR > h23-measures.csv
// Reads h23-versions.jsonl. Each version is read from the clone with `git show` and linted in
// memory with the analyzer's parser set-up: the function-counting rule and sonarjs cognitive
// complexity at threshold 0, so every function with a complexity above 0 is reported.
// Output: repo,rev,path,status,lines,functions,cc_sum,cc_max,over15. Numbers only, no source text.
import { readFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { createRequire } from "node:module";
import { spawnSync } from "node:child_process";
import { pathToFileURL } from "node:url";

const MAX_BYTES = 400_000; // larger files are generated or bundled far more often than written
const RULE_LIMIT = 15; // the rubric's cognitive complexity limit per function

/** The complexity value in a sonarjs message: "...Cognitive Complexity from 23 to the 0 allowed." */
export function ccFromMessage(message) {
  const m = /from (\d+) to/.exec(message);
  return m ? Number(m[1]) : null;
}

/** Lines of the text, a final newline adding none. */
export function lineCount(text) {
  if (!text.length) return 0;
  return text.replace(/\r\n/g, "\n").replace(/\n$/, "").split("\n").length;
}

/** Unique versions in first-seen order. */
export function uniqueVersions(rows) {
  const seen = new Map();
  for (const r of rows) seen.set(`${r.repo}\t${r.rev}\t${r.path}`, { repo: r.repo, rev: r.rev, path: r.path });
  return [...seen.values()];
}

const csvCell = (v) => (/[",\n]/.test(String(v)) ? `"${String(v).replace(/"/g, '""')}"` : String(v));

export async function makeLinter(analyzerDir, cwd, functionCounts) {
  const { rubricConfig } = await import(pathToFileURL(join(analyzerDir, "src/eslint-config.mjs")).href);
  const req = createRequire(join(analyzerDir, "package.json"));
  const { ESLint } = await import(pathToFileURL(req.resolve("eslint")).href);
  const config = rubricConfig(functionCounts).map((c) => ({ ...c, rules: { "mg/count-functions": "error", "sonarjs/cognitive-complexity": ["error", 0] } }));
  return new ESLint({ cwd, overrideConfigFile: true, errorOnUnmatchedPattern: false, overrideConfig: config });
}

export async function measure(linter, functionCounts, cwd, n, version, text) {
  const filePath = join(cwd, String(n), version.path);
  const [result] = await linter.lintText(text, { filePath });
  if (result.messages.some((m) => m.fatal)) return { status: "parse_error" };
  const cc = result.messages.filter((m) => m.ruleId === "sonarjs/cognitive-complexity").map((m) => ccFromMessage(m.message)).filter((v) => v !== null);
  const functions = functionCounts.get(filePath) ?? 0;
  functionCounts.delete(filePath);
  return { status: "ok", lines: lineCount(text), functions, cc_sum: cc.reduce((a, b) => a + b, 0), cc_max: cc.length ? Math.max(...cc) : 0, over15: cc.filter((v) => v > RULE_LIMIT).length };
}

async function main(clones) {
  const here = import.meta.dirname;
  const rows = readFileSync(join(here, "h23-versions.jsonl"), "utf8").split("\n").filter(Boolean).map((l) => JSON.parse(l));
  const cwd = resolve(clones);
  const functionCounts = new Map();
  const linter = await makeLinter(resolve(process.env.ANALYZER ?? join(here, "../../mergegrade-analyzer")), cwd, functionCounts);
  console.log("repo,rev,path,status,lines,functions,cc_sum,cc_max,over15");
  let n = 0;
  for (const v of uniqueVersions(rows)) {
    const shown = spawnSync("git", ["-C", join(cwd, v.repo), "show", `${v.rev}:${v.path}`], { encoding: "utf8", maxBuffer: 1 << 26 });
    let out;
    if (shown.status !== 0) out = { status: "not_found" };
    else if (shown.stdout.length > MAX_BYTES) out = { status: "too_large" };
    else out = await measure(linter, functionCounts, cwd, ++n, v, shown.stdout).catch(() => ({ status: "parse_error" }));
    console.log([v.repo, v.rev, v.path, out.status, out.lines ?? "", out.functions ?? "", out.cc_sum ?? "", out.cc_max ?? "", out.over15 ?? ""].map(csvCell).join(","));
    if (n % 500 === 0 && n) console.error(`measured ${n}`);
  }
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? "").href) await main(process.argv[2]);
