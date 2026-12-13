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

// DT (DT-PREREGISTRATION.md) runs the same steps on its own files with SAMPLE_OUT=dt and seed 20261225.
const OUT = process.env.SAMPLE_OUT ?? "v2c";
const SEED = OUT === "dt" ? 20261225 : 20261221;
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

/** Aside's agreement with V2's independent audit on the audited items (Amendment 2's check). */
export function auditCheck(items, labels, audit) {
  const rows = items.filter((it) => audit.has(changeKey(it))).map((it) => ({ aside: labels.get(it.item), audit: audit.get(changeKey(it)) }));
  const same = rows.filter((r) => r.aside === r.audit).length;
  return { n: rows.length, same, share: same / rows.length };
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const read = (f) => parseCsv(readFileSync(f, "utf8").replace(/\r\n/g, "\n"));
  const candidates = read(`${OUT}-candidates.csv`);
  // Amendment 2: Aside's labels on v2c-label-items.csv (item, repo, commit, path, batch).
  const items = read(`${OUT}-label-items.csv`).map((it) => ({ ...it, sha: it.commit }));
  const labels = new Map(read(`${OUT}-labels.csv`).map((r) => [r.item, r.label.trim().toUpperCase()]));
  if (items.some((it) => !labels.has(it.item))) throw new Error("some items have no label");
  const audit = new Map(read("v2-audit-result.csv").map((r) => [changeKey(r), r.label.trim().toUpperCase()]));
  const check = auditCheck(items, labels, audit);
  if (check.n !== 40) throw new Error(`${check.n} audited items found, expected 40`);
  const passed = check.share >= 0.85;
  const own = items.filter((it) => !audit.has(changeKey(it)));
  const y = own.filter((it) => labels.get(it.item) === "Y").length;
  const lines = [
    `# ${OUT === "dt" ? "DT" : "V2c"} sample (Aside labels)`,
    "",
    `- Labeller check: Aside agrees with V2's independent audit on ${check.same}/${check.n} audited items (${(check.share * 100).toFixed(1)}%), threshold 85% → **${passed ? "labels used" : `below the threshold: ${OUT === "dt" ? "DT" : "V2c"} stops`}**.`,
    `- ${OUT === "dt" ? "DT" : "V2c"} refactor candidates labelled Y: ${y} of ${own.length} (${((100 * y) / own.length).toFixed(1)}%). The audited items stay out of the sample.`,
  ];
  if (passed) {
    const split = splitOuts(read(`${OUT}-moves.csv`));
    const ps = pairs(keep(candidates, own, labels), rng(SEED), MAX_PAIRS);
    const rows = ps.flatMap((p) => [p.refactor, p.control].map((r) => ({ pair: p.pair, ...r, splitOut: split.has(changeKey(r)) ? 1 : 0 })));
    if (ps.length) writeFileSync(`${OUT}-pairs.csv`, formatCsv(rows));
    lines.push(
      `- Pairs: ${ps.length} from ${new Set(ps.map((p) => p.refactor.repo)).size} repositories → ${ps.length >= MIN_PAIRS ? "enough for a verdict" : `below ${MIN_PAIRS}: ${OUT === "dt" ? "DT" : "V2c"} stops with no verdict`}.`,
      `- File changes flagged as split-outs: ${rows.filter((r) => r.splitOut).length} (refactor ${rows.filter((r) => r.splitOut && r.group === "refactor").length}, control ${rows.filter((r) => r.splitOut && r.group === "control").length}).`,
    );
  }
  const md = [...lines, ""].join("\n");
  writeFileSync(`${OUT}-sample.md`, md);
  console.log(md);
}
