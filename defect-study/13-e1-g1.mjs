// Step 13: E1 on G1, real bug pull requests (PREREGISTRATION.md, "E1/E2/E5"). On the 17 test
// repositories, the frozen Claude v2 reviewer reads every labelled pull request once: bug
// (labels-issue.csv, the preregistered fallback) and clean (no SZZ candidate) ones, all changing
// logic. A finding is a true positive when it is within ±5 lines of a line the pull request added
// and the fix changed, and the blind strict scorer says its cause matches the defect.
// Baselines at the same number of flagged pull requests: largest diff first, and a logistic model
// of size (log changed lines, log files) and insider author, fitted on the dev repositories. They
// are compared by McNemar's exact test. Costs share e1-cost.jsonl and the US$150 cap.
//   GITHUB_TOKEN=$(gh auth token) node 13-e1-g1.mjs review | score | analyse
import { readFileSync, writeFileSync } from "node:fs";
import { readCsv } from "../validity-study/csv.mjs";
import { runIfMain } from "../validity-study/main.mjs";
import { logistic, probability } from "../validity-study/stats.mjs";
import { CLAUDE_SYSTEM_V2, FINDINGS_SCHEMA, claudeUserMessage, costOf, nearSite } from "./e1.mjs";
import { spent } from "./11-e1-review.mjs";
import { scoreKey, parseVerdict } from "./12-e1-score.mjs";
import { issueTitle } from "./gfetch.mjs";
import { addedLines, splitSets } from "./gpairs.mjs";
import { appendLine, github, readLines } from "./io.mjs";
import { inducedLines, significant } from "./szz.mjs";

const MODEL = "claude-opus-5-5";
const CAP_USD = 150;
const REVIEWS = "e1-g1-reviews.jsonl";
const SCORES = "e1-g1-scores.jsonl";

/** Labelled, logic-changing pull requests of a set: { row, label } with label "bug" or "clean". */
export function labelled(set) {
  const sets = splitSets(readCsv("split.csv"));
  const bug = new Set(readCsv("labels-issue.csv").filter((r) => r.verdict === "bug").map((r) => `${r.repo}#${r.pr}`));
  return readCsv("prs.csv")
    .filter((r) => sets.get(r.repo) === set && Number(r.logicFiles) > 0)
    .map((r) => ({ row: r, label: bug.has(`${r.repo}#${r.pr}`) ? "bug" : r.candidates === "0" ? "clean" : null }))
    .filter((x) => x.label);
}

/** The lines (new-file numbers) a pull request added that a later fix changed, per file. */
export function inducedSites(prFiles, fix, files) {
  return files.map((file) => {
    const pr = prFiles.find((f) => f.filename === file)?.patch ?? "";
    const fx = fix.files.find((f) => f.filename === file)?.patch ?? "";
    const induced = new Set(inducedLines(pr, fx));
    return { file, lines: addedLines(pr).filter((a) => induced.has(significant(a.text))).map((a) => a.line) };
  });
}

const apiKey = () => readFileSync(".env", "utf8").match(/^ANTHROPIC_API_KEY=(.+)$/m)?.[1]?.trim();
async function client() {
  const { default: Anthropic } = await import("@anthropic-ai/sdk");
  return new Anthropic({ apiKey: apiKey() });
}

async function review() {
  const pool = new Map(readLines("pool.jsonl").map((p) => [`${p.repo}#${p.number}`, p]));
  const done = new Set(readLines(REVIEWS).map((r) => r.key));
  const c = await client();
  for (const { row } of labelled("test")) {
    const key = `${row.repo}#${row.pr}`;
    if (done.has(key)) continue;
    const pr = pool.get(key);
    const user = claudeUserMessage(pr.title, pr.body, pr.files);
    if (spent() + costOf(MODEL, { input_tokens: user.length / 3 + 1000, output_tokens: 8000 }) > CAP_USD) throw new Error("cap");
    const msg = await c.messages.create({
      model: MODEL,
      max_tokens: 16000,
      system: CLAUDE_SYSTEM_V2,
      output_config: { effort: "medium", format: { type: "json_schema", schema: FINDINGS_SCHEMA } },
      messages: [{ role: "user", content: user }],
    });
    const cost = costOf(MODEL, msg.usage);
    appendLine("e1-cost.jsonl", { at: new Date().toISOString(), system: "claude-g1", model: MODEL, runKey: key, usage: msg.usage, cost });
    const text = msg.content.filter((b) => b.type === "text").map((b) => b.text).join("");
    const findings = msg.stop_reason === "refusal" ? [] : JSON.parse(text).findings;
    appendLine(REVIEWS, { key, repo: row.repo, pr: row.pr, findings, stop: msg.stop_reason, usage: msg.usage, cost });
    console.log(`${key}: ${findings.length} findings, US$${cost.toFixed(3)}; total US$${spent().toFixed(2)}`);
  }
}

async function score() {
  const get = github(process.env.GITHUB_TOKEN);
  const pool = new Map(readLines("pool.jsonl").map((p) => [`${p.repo}#${p.number}`, p]));
  const fixes = new Map(readLines("fixes.jsonl").map((f) => [f.key, f]));
  const candidates = readCsv("candidates.csv").filter((x) => /^[0-9a-f]{40}$/.test(x.fixSha));
  const pairs = readCsv("labels-issue.csv").filter((r) => r.verdict === "bug");
  const template = readFileSync("g-score-prompt.md", "utf8").split("\n---\n")[1].trim();
  const done = new Set(readLines(SCORES).map((s) => s.key));
  const c = await client();
  for (const r of readLines(REVIEWS)) {
    const pr = pool.get(r.key);
    for (const pair of pairs.filter((p) => `${p.repo}#${p.pr}` === r.key)) {
      const fix = fixes.get(`${pair.repo}@${pair.fixSha}`);
      const files = [...new Set(candidates.filter((x) => x.repo === pair.repo && x.pr === pair.pr && x.fixSha === pair.fixSha).map((x) => x.file))];
      const issues = pair.bugIssues.split(" ").filter(Boolean);
      const titles = (await Promise.all(issues.map((n) => issueTitle(get, pair.repo, n)))).filter(Boolean);
      const defect = `${titles.join("; ")}${titles.length ? " — " : ""}fixed by: ${fix.message.split("\n")[0]}`;
      for (const s of inducedSites(pr.files, fix, files)) {
        for (const f of nearSite(r.findings, s.file, s.lines)) {
          const key = `${scoreKey(r.key, f)}@${pair.fixSha.slice(0, 10)}`;
          if (done.has(key)) continue;
          const msg = await c.messages.create({ model: MODEL, max_tokens: 2000, output_config: { effort: "low" }, messages: [{ role: "user", content: template.replace("{defect}", defect).replace("{category}", f.category).replace("{cause}", f.cause) }] });
          const cost = costOf(MODEL, msg.usage);
          appendLine("e1-cost.jsonl", { at: new Date().toISOString(), system: "scorer-g1", model: MODEL, runKey: key, usage: msg.usage, cost });
          const text = msg.content.filter((b) => b.type === "text").map((b) => b.text).join("");
          appendLine(SCORES, { key, prKey: r.key, fixSha: pair.fixSha, finding: f, verdict: parseVerdict(text), reply: text, cost });
        }
      }
    }
  }
  console.log(`scored; total US$${spent().toFixed(2)}`);
}

/** McNemar's exact two-sided p for discordant counts b and c. */
export function mcnemar(b, c) {
  const n = b + c;
  if (!n) return 1;
  let tail = 0;
  const k = Math.min(b, c);
  let coef = 1;
  for (let i = 0; i <= n; i++) {
    if (i > 0) coef = (coef * (n - i + 1)) / i;
    if (i <= k) tail += coef;
  }
  return Math.min(1, (2 * tail) / 2 ** n);
}

function analyse() {
  const test = labelled("test");
  const R = new Map(readLines(REVIEWS).map((r) => [r.key, r]));
  const S = readLines(SCORES);
  const tpByFinding = new Set(S.filter((s) => s.verdict === "match").map((s) => s.key.split("@")[0]));
  const rows = test.filter((t) => R.has(`${t.row.repo}#${t.row.pr}`)).map((t) => {
    const r = R.get(`${t.row.repo}#${t.row.pr}`);
    const tp = r.findings.filter((f) => tpByFinding.has(scoreKey(r.key, f))).length;
    return { key: r.key, row: t.row, bug: t.label === "bug", findings: r.findings.length, tp, flagged: r.findings.length > 0, changed: Number(t.row.changed) };
  });
  const allFindings = rows.reduce((s, r) => s + r.findings, 0);
  const tp = rows.reduce((s, r) => s + r.tp, 0);
  const bugs = rows.filter((r) => r.bug);
  const recall = bugs.filter((r) => r.tp > 0).length / bugs.length;
  const precision = allFindings ? tp / allFindings : 0;
  const k = rows.filter((r) => r.flagged).length;
  // Baseline 1: largest diffs. Baseline 2 (preregistered): logistic of size and prior activity
  // (log changed lines, log prior commits on the touched files; 14-e1-prior.mjs), fitted on the dev
  // repositories. Extra, not preregistered: size and insider author.
  const prior = new Map(readLines("e1-prior.jsonl").map((p) => [p.key, p.priorCommits]));
  const xA = (r) => [Math.log1p(Number(r.changed)), Math.log1p(prior.get(`${r.repo}#${r.pr}`) ?? 0)];
  const xB = (r) => [Math.log1p(Number(r.changed)), Math.log1p(Number(r.files)), Number(r.insider)];
  const dev = labelled("dev").filter((d) => prior.has(`${d.row.repo}#${d.row.pr}`));
  const yDev = dev.map((d) => (d.label === "bug" ? 1 : 0));
  const coefA = logistic(dev.map((d) => xA(d.row)), yDev);
  const coefB = logistic(dev.map((d) => xB(d.row)), yDev);
  const topK = (score) => new Set([...rows].sort((a, b) => score(b) - score(a)).slice(0, k).map((r) => r.key));
  const flags = {
    reviewer: new Set(rows.filter((r) => r.flagged).map((r) => r.key)),
    largestDiff: topK((r) => r.changed),
    logistic: topK((r) => probability(xA(r.row), coefA)),
    logisticSizeAuthor: topK((r) => probability(xB(r.row), coefB)),
  };
  const correct = (set, r) => (set.has(r.key) ? r.bug : !r.bug);
  const compare = (name) => {
    let b = 0, c = 0;
    for (const r of rows) {
      const a = correct(flags.reviewer, r), o = correct(flags[name], r);
      if (a && !o) b++;
      if (!a && o) c++;
    }
    return { reviewerOnlyCorrect: b, baselineOnlyCorrect: c, p: mcnemar(b, c), bugsAmongFlagged: rows.filter((r) => flags[name].has(r.key) && r.bug).length };
  };
  const out = {
    pullRequests: rows.length, bug: bugs.length, clean: rows.length - bugs.length,
    findings: allFindings, truePositiveFindings: tp, precision: +precision.toFixed(3), recall: +recall.toFixed(3),
    flaggedPullRequests: k, cleanFlagRate: +(rows.filter((r) => !r.bug && r.flagged).length / (rows.length - bugs.length)).toFixed(3),
    reviewerBugsAmongFlagged: rows.filter((r) => r.flagged && r.bug).length,
    largestDiff: compare("largestDiff"), logisticSizePrior: compare("logistic"), extraLogisticSizeAuthor: compare("logisticSizeAuthor"),
    devForLogistic: dev.length,
    costReviews: +readLines(REVIEWS).reduce((s, r) => s + r.cost, 0).toFixed(2), costScoring: +S.reduce((s, r) => s + r.cost, 0).toFixed(2),
  };
  writeFileSync("e1-g1-analysis.json", JSON.stringify(out, null, 2));
  console.log(JSON.stringify(out, null, 2));
}

runIfMain(import.meta.url, async () => {
  const step = process.argv[2];
  if (step === "review") await review();
  else if (step === "score") await score();
  else if (step === "analyse") analyse();
  else throw new Error("step: review | score | analyse");
});
