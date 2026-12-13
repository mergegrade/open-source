// V2c step 4 (V2C-PREREGISTRATION.md): keep refactor candidates the labeller said Y, match each to a
// control of the same repository with V2's pairs() (≤ 15 a repository, ≤ 400 in all, seed 20261221),
// and flag a file change whose code a split-out took (the M detector's rule, run while mining).
//   node v2c-sample.mjs   → v2c-pairs.csv, v2c-sample.md
import { readFileSync, writeFileSync } from "node:fs";
import { formatCsv, parseCsv } from "../validity-study/csv.mjs";
import { SPLIT_SHARE } from "./move-detect.mjs";
import { rng } from "./sample.mjs";
import { changeKey } from "./v2-score.mjs";
import { pairs } from "./v2-sample.mjs";

const SEED = 20261221;
export const MAX_PAIRS = 400;
export const MIN_PAIRS = 130;

/** Commit and path of every file change that code was split out of into a new file. */
export function splitOuts(moves) {
  return new Set(moves.filter((m) => m.fromDeleted !== "true" && Number(m.toShare) >= SPLIT_SHARE).map((m) => `${m.repo}@${m.sha}:${m.from}`));
}

/** Controls, plus refactor candidates labelled Y. */
export function keep(candidates, items, labels) {
  const yes = new Set(items.filter((it) => labels.get(it.item) === "Y").map(changeKey));
  return candidates.filter((r) => r.group === "control" || yes.has(changeKey(r)));
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const read = (f) => parseCsv(readFileSync(f, "utf8"));
  const candidates = read("v2c-candidates.csv");
  const items = read("v2c-items.csv");
  const labels = new Map(read("v2c-labels.csv").map((r) => [r.item, r.label]));
  if (items.some((it) => !labels.has(it.item))) throw new Error("some items have no label");
  const split = splitOuts(read("v2c-moves.csv"));
  const ps = pairs(keep(candidates, items, labels), rng(SEED), MAX_PAIRS);
  const rows = ps.flatMap((p) => [p.refactor, p.control].map((r) => ({ pair: p.pair, ...r, splitOut: split.has(changeKey(r)) ? 1 : 0 })));
  writeFileSync("v2c-pairs.csv", formatCsv(rows));
  const y = items.filter((it) => labels.get(it.item) === "Y").length;
  const md = [
    "# V2c sample",
    "",
    `- Refactor candidates labelled Y: ${y} of ${items.length} (${((100 * y) / items.length).toFixed(1)}%).`,
    `- Pairs: ${ps.length} from ${new Set(ps.map((p) => p.refactor.repo)).size} repositories → ${ps.length >= MIN_PAIRS ? "enough for a verdict" : `below ${MIN_PAIRS}: descriptive only`}.`,
    `- File changes flagged as split-outs: ${rows.filter((r) => r.splitOut).length} (refactor ${rows.filter((r) => r.splitOut && r.group === "refactor").length}, control ${rows.filter((r) => r.splitOut && r.group === "control").length}).`,
    "",
  ].join("\n");
  writeFileSync("v2c-sample.md", md);
  console.log(md);
}
