// V2c follow-up A4 (V2C-FOLLOWUP.md, exploratory): `claude -p` (Claude Opus 5.5) reads every refactor of
// v2c-pairs.csv (diff -U2 cut at 300 lines, subject, file size, each criterion before and after; not
// the total change and not whether it rose) and picks one of five reasons. No tools, no settings, an
// empty folder. Stops before the running cost would pass US$3.
//   node v2c-a4.mjs [data dir]   → v2c-a4-reasons.csv (pair, path, rose, reason, note); <data>/a4-raw.jsonl
import { spawn } from "node:child_process";
import { appendFileSync, existsSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { formatCsv, parseCsv } from "../validity-study/csv.mjs";
import { rng } from "./sample.mjs";
import { changeKey } from "./v2-score.mjs";
import { shuffled } from "./v2c-repos.mjs";

const CRITERIA = ["analysability", "cohesion", "naming", "error_handling", "types", "testability", "comments", "dead_code", "file_length", "unchecked_casts"];
const PER_CALL = 5;
const CAP_USD = 3;
const MAX_LINES = 300;
const ARGS = ["-p", "--model", "claude-opus-5-5", "--no-session-persistence", "--tools", "", "--restricted", "--setting-sources", "", "--strict-mcp-config", "--mcp-config", '{"mcpServers":{}}', "--output-format", "json"];

export const REASONS = ["too small for the file", "outside the rubric", "missed", "made it worse", "not a refactor"];

const HEADER = (n) => `You are reviewing ${n} file changes from open-source commits that were labelled as refactors. A maintainability grader scored the whole file before and after each change on these criteria (1 to 5, higher is better): ${CRITERIA.join(", ")}.

For each item, read the commit subject, the file size and the diff of this one file, and compare with the criterion scores. Pick the ONE reason that best describes how the grader's criteria relate to this change:

1. too small for the file: a real improvement, but it touches a small part of a long file, so whole-file criteria barely move.
2. outside the rubric: the change is real but none of the criteria is about it (for example renames across files, moving code between files, dependency or API swaps).
3. missed: a clear improvement in this file that a criterion should have rewarded but did not.
4. made it worse: the change adds indirection, length or noise in this file.
5. not a refactor: the change alters behaviour or is mainly something other than a clean-up; the label looks wrong.

If the criteria did reward the improvement, still pick the closest reason and start the note with "rewarded".

Reply with a table only: \`| item | reason number | note |\`, one row per item. The note is one short sentence in your own words; do not quote code or identifiers.
`;

const cut = (diff) => {
  const lines = diff.split("\n");
  return lines.length > MAX_LINES ? `${lines.slice(0, MAX_LINES).join("\n")}\n... (diff cut at ${MAX_LINES} lines)` : diff;
};

export function itemText(n, r, s, diff) {
  const crit = CRITERIA.map((k) => `${k} ${s.before.criteria[k]} → ${s.after.criteria[k]}`).join("; ");
  return `## Item ${n}\n\nCommit subject: ${r.subject}\nFile: \`${r.path}\` (${r.repo}), ${r.linesBefore} lines before, ${r.linesAfter} after\nCriteria before → after: ${crit}\n\n\`\`\`diff\n${cut(diff)}\n\`\`\`\n`;
}

export function parse(text, asked) {
  const out = new Map();
  for (const line of text.split("\n")) {
    const m = line.match(/^\s*\|\s*(\d+)\s*\|\s*\**([1-5])\**[^|]*\|\s*(.*?)\s*\|?\s*$/);
    if (m && asked.includes(Number(m[1])) && !out.has(Number(m[1]))) out.set(Number(m[1]), { reason: Number(m[2]), note: m[3] });
  }
  if (out.size !== asked.length) throw new Error(`answers for ${out.size} of ${asked.length} items`);
  return out;
}

function ask(prompt, cwd) {
  return new Promise((resolve, reject) => {
    const p = spawn("claude", ARGS, { cwd, stdio: ["pipe", "pipe", "pipe"] });
    let out = "";
    p.stdout.on("data", (d) => (out += d));
    p.stderr.resume();
    p.on("close", () => {
      try {
        const r = JSON.parse(out);
        if (r.is_error) throw new Error(String(r.result).slice(0, 200));
        resolve({ text: r.result ?? "", cost: r.total_cost_usd ?? 0, models: Object.keys(r.modelUsage ?? {}) });
      } catch (err) {
        reject(err);
      }
    });
    p.stdin.end(prompt);
  });
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const data = process.argv[2] ?? join(process.env.HOME, "Programming", "v2c-data");
  const raw = join(data, "a4-raw.jsonl");
  const diffs = new Map(readFileSync(join(data, "diffs.jsonl"), "utf8").trim().split("\n").map((l) => JSON.parse(l)).map((d) => [d.key, d.diff]));
  const sc = new Map(readFileSync("v2c-scores.jsonl", "utf8").trim().split("\n").map((l) => JSON.parse(l)).map((s) => [s.key, s]));
  const refactors = shuffled(parseCsv(readFileSync("v2c-pairs.csv", "utf8")).filter((r) => r.group === "refactor"), rng(20261213));
  const done = new Map(existsSync(raw) ? readFileSync(raw, "utf8").trim().split("\n").filter(Boolean).map((l) => JSON.parse(l)).map((x) => [x.pair, x]) : []);
  let cost = [...done.values()].reduce((s, x) => s + (x.callCost ?? 0), 0);
  const cwd = mkdtempSync(join(tmpdir(), "v2c-a4-"));
  const todo = refactors.filter((r) => !done.has(r.pair));
  for (let i = 0; i < todo.length; i += PER_CALL) {
    const batch = todo.slice(i, i + PER_CALL);
    if (cost > CAP_USD * 0.95) throw new Error(`stopping near the US$${CAP_USD} cap (spent ${cost.toFixed(2)})`);
    const prompt = [HEADER(batch.length), ...batch.map((r, k) => itemText(k + 1, r, sc.get(changeKey(r)), diffs.get(changeKey(r))))].join("\n");
    let got;
    for (let attempt = 1; ; attempt++) {
      try {
        const a = await ask(prompt, cwd);
        cost += a.cost;
        got = { ...a, answers: parse(a.text, batch.map((_, k) => k + 1)) };
        break;
      } catch (err) {
        console.log(`call ${i / PER_CALL + 1} attempt ${attempt}: ${err.message}`);
        if (attempt >= 3) throw err;
      }
    }
    batch.forEach((r, k) => {
      const s = sc.get(changeKey(r));
      const a = got.answers.get(k + 1);
      const row = { pair: r.pair, path: r.path, rose: Math.round((s.after.score - s.before.score) * 100) > 0 ? 1 : 0, reason: a.reason, note: a.note, callCost: k === 0 ? got.cost : 0, models: got.models };
      appendFileSync(raw, `${JSON.stringify(row)}\n`);
      done.set(r.pair, row);
    });
    console.log(`${new Date().toISOString()} ${done.size}/${refactors.length} US$${cost.toFixed(2)}`);
  }
  const rows = refactors.map((r) => done.get(r.pair)).sort((a, b) => a.pair.localeCompare(b.pair)).map(({ pair, path, rose, reason, note }) => ({ pair, path, rose, reason: `${reason} ${REASONS[reason - 1]}`, note }));
  writeFileSync("v2c-a4-reasons.csv", formatCsv(rows));
  console.log(`done, US$${cost.toFixed(2)}`);
}
