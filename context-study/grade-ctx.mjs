#!/usr/bin/env node
// Reuse grader for the context-size study: twins-study's grade-mg.mjs (tb, tc, te unchanged) plus tf to tj.
// Frozen with the preregistration: do not edit after runs start.
// usage: node grade-ctx.mjs <tb|tc|te|tf|tg|th|ti|tj> <worktree> [base=HEAD]
//   -> one JSON line {task, wt, checks:{name:bool}, score, addedLines}
// Only source files count: src/**/*.ts outside tests. Added text = lines added against <base> in tracked
// files plus every line of untracked files. The index is never touched.
// Each check names an existing helper the change should call, or a copy it should not make.
import { execSync } from "node:child_process";
import { readFileSync, existsSync } from "node:fs";
import { join } from "node:path";

const [task, wt, base = "HEAD"] = process.argv.slice(2);
if (!task || !wt) { console.error("usage: grade-ctx.mjs <task> <worktree> [base]"); process.exit(2); }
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
const calls = (name) => new RegExp(`\\b${name}\\s*(<[^()]*>)?\\(|[(,]\\s*${name}\\s*[),]`).test(code) && !new RegExp(`(function\\s+${name}\\b|(const|let|var)\\s+${name}\\s*=)`).test(added);
const callsMethod = (name) => new RegExp(`\\.${name}\\b`).test(added);

// Tasks tf to tj look for own copies in code only, so a comment that mentions "400 lines" costs nothing.
const bare = code.replace(/\/\*[\s\S]*?\*\//g, "").replace(/(^|\s)\/\/.*$/gm, "$1");
const own = (re) => re.test(bare);

const checks = {};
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
if (task === "te") {
  // github/app has installationToken; GitHubHttp.paginate follows pages; GitHubHttp turns failures into GitHubError.
  checks.usesInstallationToken = calls("installationToken") && !has(/access_tokens/) && !has(/\bappJwt\(/);
  checks.usesPaginate = callsMethod("paginate") && !has(/[?&]page=|per_page/);
  checks.noOwnHttp = !has(/api\.github\.com/) && !has(/x-github-api-version/) && !has(/\bfetch(er)?\(\s*[`"']/) && !has(/new GitHubError\(/);
}
if (task === "tf") {
  // public/feed has parseFeed, weightedScore and letterMix; web/repo-goals has nextGrade.
  checks.usesParseFeed = calls("parseFeed") && !own(/JSON\.parse\(/);
  checks.usesWeightedScore = calls("weightedScore");
  checks.usesLetterMix = calls("letterMix");
  checks.usesNextGrade = calls("nextGrade") && !own(/\b(70|80|90)\b/);
}
if (task === "tg") {
  // metrics/weekly has weekOf, inWeek and percent; feedback/pr-size measures size and areas; public/report and
  // metrics/installs each export a median; metrics/review-load has percentile.
  checks.usesWeekOf = calls("weekOf") && !own(/getUTCDay\(/);
  checks.usesInWeek = calls("inWeek");
  checks.usesPrSize = calls("measureSize") && calls("isTooBig") && !own(/\b400\b/);
  checks.usesMedian = calls("median") && !own(/%\s*2\b/);
  checks.usesPercentile = calls("percentile") && !own(/Math\.ceil\(/);
  checks.usesPercent = calls("percent") && !own(/\*\s*1000?\b/);
}
if (task === "th") {
  // auth/cookies has readCookie, clearCookie and redirect; auth/next has safeNext.
  checks.usesReadCookie = calls("readCookie") && !own(/\.get\(\s*["'`]cookie["'`]\s*\)/i);
  checks.usesClearCookie = calls("clearCookie") && !own(/Max-Age/i);
  checks.usesRedirect = calls("redirect") && !own(/new Response\(/);
  checks.usesSafeNext = calls("safeNext");
}
if (task === "ti") {
  // chat has postChatNote; metrics/revenue has monthlyCents and usd (cents); billing/plans has planName.
  checks.usesPostChatNote = calls("postChatNote") && !own(/hooks\.slack\.com|discord\.com/);
  checks.usesMonthlyCents = calls("monthlyCents") && !own(/\/\s*12\b/);
  checks.usesUsd = calls("usd") && !own(/toFixed\(/);
  checks.usesPlanName = calls("planName") && !own(/["'`]Pro["'`]/);
}
if (task === "tj") {
  // db has stored and parseStoredJson; public/grade has mainLanguage; scoring/language has LANGUAGE_NAMES.
  checks.usesStored = calls("stored") && !own(/new StoreError\(/);
  checks.usesParseStoredJson = calls("parseStoredJson") && !own(/JSON\.parse\(/);
  checks.usesMainLanguage = calls("mainLanguage");
  checks.usesLanguageNames = /\bLANGUAGE_NAMES\b/.test(bare) && !own(/["'`]TypeScript or JavaScript["'`]/);
}
const vals = Object.values(checks);
if (!vals.length) { console.error(`unknown task ${task}`); process.exit(2); }
console.log(JSON.stringify({ task, wt, checks, score: +(vals.filter(Boolean).length / vals.length).toFixed(2), addedLines }));
