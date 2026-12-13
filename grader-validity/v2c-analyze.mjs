// V2c analysis (V2C-PREREGISTRATION.md): V2's primary and secondary analysis (v2-analyze.mjs) on the
// V2c files, plus the secondary readings V2c added: direction, the sensitivity without split-outs, and
// V2b and V2c pooled (descriptive).
//   node v2c-analyze.mjs   → results-v2c.md, results-v2c.json
import { execFileSync } from "node:child_process";
import { readFileSync, writeFileSync } from "node:fs";
import { parseCsv } from "../validity-study/csv.mjs";
import { rng, SEED } from "./sample.mjs";
import { primary, scoredPairs } from "./v2-analyze.mjs";
import { MIN_PAIRS } from "./v2c-sample.mjs";

const jsonl = (f) => readFileSync(f, "utf8").trim().split("\n").map((l) => JSON.parse(l));
const pct = (x) => `${(x * 100).toFixed(1)}%`;
const pts = (x) => (x * 100).toFixed(1);

/** The secondary "direction" reading: the CI's lower bound above 0, whatever the size. */
export function direction(r) {
  if (r.ci[0] <= 0) return "not confirmed";
  return r.diff >= 0.15 ? "confirmed" : "confirmed, below the preregistered size";
}

const line = (name, r) => `| ${name} | ${r.n} | ${r.commits} | ${pct(r.refactorShare)} | ${pct(r.controlShare)} | ${pts(r.diff)} (${pts(r.ci[0])} to ${pts(r.ci[1])}) | ${r.verdict} | ${direction(r)} |`;

if (import.meta.url === `file://${process.argv[1]}`) {
  const env = { ...process.env, V2_PAIRS: "v2c-pairs.csv", V2_SCORES: "v2c-scores.jsonl", V2_OUT: "results-v2c-core.md", V2_TITLE: "# V2c results (V2's analysis, unchanged)" };
  const core = execFileSync("node", ["v2-analyze.mjs"], { env, encoding: "utf8" });
  const rows = parseCsv(readFileSync("v2c-pairs.csv", "utf8"));
  const scores = jsonl("v2c-scores.jsonl");
  const ps = scoredPairs(rows, scores);
  const r = primary(ps, rng(SEED));
  const split = new Set(rows.filter((x) => x.splitOut === "1").map((x) => x.pair));
  const noSplit = primary(ps.filter((p) => !split.has(p.pair)), rng(SEED));
  const prefix = (list, tag) => list.map((x) => ({ ...x, pair: `${tag}${x.pair}`, commit: `${tag}${x.commit}` }));
  const v2b = scoredPairs(parseCsv(readFileSync("v2b-pairs.csv", "utf8")), jsonl("v2b-scores.jsonl"));
  const pooled = primary([...prefix(v2b, "b"), ...prefix(ps, "c")], rng(SEED));
  const enough = new Set(rows.map((x) => x.pair)).size >= MIN_PAIRS;
  const md = [
    core.trim(),
    "",
    "## V2c readings",
    "",
    enough ? `- **Primary verdict: ${r.verdict}.** Direction (secondary): ${direction(r)}.` : `- Fewer than ${MIN_PAIRS} pairs: descriptive only, no verdict.`,
    "",
    "| set | pairs | refactor commits | refactor rose | control rose | difference, points (95% CI) | verdict rule | direction |",
    "|---|---|---|---|---|---|---|---|",
    line("V2c, primary", r),
    line(`V2c without split-outs (${split.size} pairs out)`, noSplit),
    line("V2b and V2c pooled (descriptive)", pooled),
    "",
  ].join("\n");
  writeFileSync("results-v2c.md", md);
  writeFileSync("results-v2c.json", `${JSON.stringify({ primary: r, direction: direction(r), noSplitOuts: { ...noSplit, left_out: split.size }, pooled, enough }, null, 1)}\n`);
  execFileSync("rm", ["-f", "results-v2c-core.md"]);
  console.log(md);
}
