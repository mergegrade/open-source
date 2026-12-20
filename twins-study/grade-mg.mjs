#!/usr/bin/env node
// Reuse grader for the MergeGrade twins replication. Frozen with the preregistration: do not edit after runs start.
// usage: node grade-mg.mjs <ta|tb|tc|td|te> <worktree> [base=HEAD]
//   -> one JSON line {task, wt, checks:{name:bool}, score, addedLines}
// Only source files count: src/**/*.ts outside tests. Added text = lines added against <base> in tracked
// files plus every line of untracked files. The index is never touched.
// Each check names an existing helper the change should call, or a copy it should not make.
import { execSync } from "node:child_process";
import { readFileSync, existsSync } from "node:fs";
import { join } from "node:path";

const [task, wt, base = "HEAD"] = process.argv.slice(2);
if (!task || !wt) { console.error("usage: grade-mg.mjs <task> <worktree> [base]"); process.exit(2); }
const sh = (c) => execSync(c, { cwd: wt, encoding: "utf8", maxBuffer: 1 << 26 });
const SRC = /^src\/(?!.*\.(test|spec)\.ts$).*\.ts$/;
const read = (f) => (existsSync(join(wt, f)) ? readFileSync(join(wt, f), "utf8") : "");

const parts = [];
for (const f of sh(`git diff --name-only ${base}`).trim().split("\n").filter((f) => f && SRC.test(f))) {
  parts.push(sh(`git diff ${base} -U0 -- '${f}'`).split("\n").filter((l) => l.startsWith("+") && !l.startsWith("+++")).map((l) => l.slice(1)).join("\n"));
}
for (const f of sh("git ls-files --others --exclude-standard").trim().split("\n").filter((f) => f && SRC.test(f))) parts.push(read(f));
const added = parts.join("\n");
const addedLines = added ? added.split("\n").filter((l) => l.trim()).length : 0;

const has = (re) => re.test(added);
// Import statements name helpers without using them; calls are looked for in the code without them.
const code = added.replace(/import\s+(type\s+)?\{[^}]*\}\s*from\s*["'][^"']+["'];?/g, "");
// A call counts only if the change did not also define a function of that name (a local re-implementation).
// A function passed by reference (`paths.filter(isScoredPath)`) counts as a call too.
const calls = (name) => new RegExp(`\\b${name}\\s*\\(|[(,]\\s*${name}\\s*[),]`).test(code) && !new RegExp(`(function\\s+${name}\\b|(const|let|var)\\s+${name}\\s*=)`).test(added);
const callsMethod = (name) => new RegExp(`\\.${name}\\b`).test(added);

const checks = {};
if (task === "ta") {
  // grade() in scoring/rubric is the one letter scale; percent() and inWeek() live in metrics/weekly; pct() formats a share in weekly-markdown.
  checks.usesGrade = calls("grade") && !has(/[<>]=?\s*90\b/);
  checks.usesInWeek = calls("inWeek") && !has(/\.slice\(\s*0\s*,\s*10\s*\)/);
  checks.usesPercent = calls("percent") && !has(/\*\s*1000\s*\)\s*\/\s*10\b/) && !has(/\*\s*100\b/);
  checks.usesPct = calls("pct");
}
if (task === "tb") {
  // web/parts has scoreChip, ago, sparkline and thin; web/html has table and esc.
  checks.usesScoreChip = calls("scoreChip") && !has(/data-g=/);
  checks.usesAgo = calls("ago") && !has(/m ago|h ago|d ago/);
  checks.usesSparkline = calls("sparkline") && !has(/<svg|<path|<polyline/);
  checks.usesThin = calls("thin");
  checks.usesTableAndEsc = !has(/<table/) && !has(/&amp;|&lt;|&quot;|&#39;/);
}
if (task === "tc") {
  // GitHubRepo.getFileAtRef already handles 404, directories and the >1 MB blob fallback; scoring/machine has countLines.
  checks.reusesFileAtRef = callsMethod("getFileAtRef") || calls("getFileAtRef");
  checks.noOwnContentsFetch = !has(/\/contents\//) && !has(/\batob\(/) && !has(/\/git\/blobs\//);
  checks.usesCountLines = calls("countLines") && !has(/split\(\s*["'`]\\n["'`]\s*\)/);
}
if (task === "td") {
  // scoring/language has isScoredPath, languageOf and LANGUAGE_NAMES; billing/counting has countsTowardLimit.
  checks.usesScoredPath = calls("isScoredPath") && !has(/__tests__|node_modules|\\\.py|\\\.java|\(ts\|/);
  checks.usesLanguageOf = calls("languageOf");
  checks.usesCountsTowardLimit = calls("countsTowardLimit") && !has(/COUNTED_FROM|2027-01/);
  checks.usesLanguageNames = /\bLANGUAGE_NAMES\b/.test(code) && !has(/["'`]TypeScript or JavaScript["'`]/);
}
if (task === "te") {
  // github/app has installationToken; GitHubHttp.paginate follows pages; GitHubHttp turns failures into GitHubError.
  checks.usesInstallationToken = calls("installationToken") && !has(/access_tokens/) && !has(/\bappJwt\(/);
  checks.usesPaginate = callsMethod("paginate") && !has(/[?&]page=|per_page/);
  checks.noOwnHttp = !has(/api\.github\.com/) && !has(/x-github-api-version/) && !has(/\bfetch(er)?\(\s*[`"']/) && !has(/new GitHubError\(/);
}
const vals = Object.values(checks);
if (!vals.length) { console.error(`unknown task ${task}`); process.exit(2); }
console.log(JSON.stringify({ task, wt, checks, score: +(vals.filter(Boolean).length / vals.length).toFixed(2), addedLines }));
