// Step 12: E1 scoring (PREREGISTRATION.md, "G2 and G3", Scoring). Location is checked here: same
// file, within ±5 lines of the defect site. Cause is judged by Claude with g-score-prompt.md, blind
// to the system and the version: the scorer sees only the defect description and one finding.
// Costs go to e1-cost.jsonl under the same US$150 cap. Resumable: e1-scores.jsonl.
//   node 12-e1-score.mjs --system clef --prompt v3 --source g2 --set dev
import { existsSync, readFileSync } from "node:fs";
import { parseArgs } from "node:util";
import { runIfMain } from "../validity-study/main.mjs";
import { costOf, nearSite, siteLines } from "./e1.mjs";
import { frozenPairs, spent } from "./11-e1-review.mjs";
import { appendLine, readLines } from "./io.mjs";

const SCORER = "claude-opus-5-5";
const CAP_USD = 150;

/** The defect's site(s) per file: G2 records one line; G3 compares the two versions. */
export function sites(pair) {
  if (pair.file) return [{ file: pair.file, lines: [pair.line] }];
  return pair.files.map((file) => {
    const d = pair.defective.find((f) => f.filename === file)?.patch ?? "";
    const c = pair.clean.find((f) => f.filename === file)?.patch ?? "";
    return { file, lines: siteLines(d, c) };
  });
}

const template = () => readFileSync("g-score-prompt.md", "utf8").split("\n---\n")[1].trim();
/** The scorer's one-word answer, tolerating backticks, bold and trailing words. */
export function parseVerdict(text) {
  // The scorer sometimes explains first: the verdict is then on the last non-empty line.
  const lines = String(text).split("\n").map((l) => l.trim()).filter(Boolean);
  const first = verdictOf(lines[0] ?? "");
  return first !== "unclear" ? first : verdictOf(lines.at(-1) ?? "");
}

function verdictOf(line) {
  const t = String(line).toLowerCase().replace(/[`*_"'.]/g, "").trim();
  if (/^no[- ]?match\b/.test(t)) return "no-match";
  if (/^match\b/.test(t)) return "match";
  return "unclear";
}

export const scoreKey = (runKey, f) => `${runKey}#${f.file}:${f.line}:${f.category}:${f.cause.slice(0, 40)}`;

runIfMain(import.meta.url, async () => {
  const { values } = parseArgs({ options: { system: { type: "string" }, prompt: { type: "string" }, source: { type: "string", default: "g2" }, set: { type: "string", default: "dev" } } });
  const pairs = new Map(frozenPairs(`${values.source}-pairs.jsonl`).map((p) => [p.id, p]));
  const reviews = readLines("e1-reviews.jsonl").filter((r) => r.system === values.system && r.prompt === values.prompt && r.source === values.source && r.set === values.set);
  const key = readFileSync(".env", "utf8").match(/^ANTHROPIC_API_KEY=(.+)$/m)?.[1]?.trim();
  if (!key) throw new Error("no ANTHROPIC_API_KEY in defect-study/.env");
  const { default: Anthropic } = await import("@anthropic-ai/sdk");
  const client = new Anthropic({ apiKey: key });
  const done = new Set(readLines("e1-scores.jsonl").map((s) => s.key));
  let calls = 0;
  for (const r of reviews.filter((r) => r.version === "defective")) {
    const pair = pairs.get(r.pairId);
    for (const s of sites(pair)) {
      for (const f of nearSite(r.findings, s.file, s.lines)) {
        const k = scoreKey(r.runKey, f);
        if (done.has(k)) continue;
        const prompt = template().replace("{defect}", pair.defect).replace("{category}", f.category).replace("{cause}", f.cause);
        if (spent() + 0.05 > CAP_USD) throw new Error("cap reached before scoring");
        const msg = await client.messages.create({ model: SCORER, max_tokens: 2000, output_config: { effort: "low" }, messages: [{ role: "user", content: prompt }] });
        const cost = costOf(SCORER, msg.usage);
        appendLine("e1-cost.jsonl", { at: new Date().toISOString(), system: "scorer", model: SCORER, runKey: k, usage: msg.usage, cost });
        const text = msg.content.filter((b) => b.type === "text").map((b) => b.text).join("");
        appendLine("e1-scores.jsonl", { key: k, runKey: r.runKey, pairId: r.pairId, system: values.system, prompt: values.prompt, source: values.source, set: values.set, finding: f, verdict: parseVerdict(text), reply: text, cost });
        calls++;
      }
    }
  }
  console.log(`scored ${calls} findings near sites; spent so far US$${spent().toFixed(4)}`);
});
