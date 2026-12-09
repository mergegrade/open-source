// V2b step 2 (V2B-PREREGISTRATION.md), after the labeller's tables are saved as v2b-labels.csv
// (item,label): check the labeller against V2's audit, keep refactor candidates labelled Y and
// match them to controls exactly as V2 did (v2-sample.mjs pairs()).
//   node v2b-sample.mjs   → v2b-pairs.csv (primary), v2b-pairs-all.csv (sensitivity), v2b-labels-summary.md
import { readFileSync, writeFileSync } from "node:fs";
import { formatCsv, parseCsv } from "../validity-study/csv.mjs";
import { rng, SEED } from "./sample.mjs";
import { pairs } from "./v2-sample.mjs";

export const MIN_PAIRS = 40;
export const CONSISTENCY = 0.85;

const key = (r) => `${r.repo}@${r.sha}:${r.path}`;

/** Share of V2-audited items whose new label matches the V2 audit label. */
export function consistency(items, labels, audit) {
  const old = new Map(audit.map((a) => [key(a), a.label.trim().toUpperCase()]));
  const checked = items.filter((it) => old.has(key(it)) && labels.has(it.item));
  const same = checked.filter((it) => labels.get(it.item) === old.get(key(it))).length;
  return { n: checked.length, same, share: checked.length ? same / checked.length : NaN };
}

/** Candidate rows for pairs(): controls, plus refactors labelled Y (V2-audited ones only if includeAudited). */
export function keep(candidates, items, labels, includeAudited) {
  const yes = new Set(items.filter((it) => labels.get(it.item) === "Y" && (includeAudited || it.audited !== "1")).map(key));
  return candidates.filter((r) => r.group === "control" || yes.has(key(r)));
}

export function readLabels(rows) {
  const out = new Map();
  for (const r of rows) {
    const label = String(r.label ?? "").trim().toUpperCase();
    if (label !== "Y" && label !== "N") throw new Error(`item ${r.item}: label must be Y or N, got "${r.label}"`);
    out.set(String(r.item).trim(), label);
  }
  return out;
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const candidates = parseCsv(readFileSync("v2-candidates.csv", "utf8"));
  const items = parseCsv(readFileSync("v2b-items.csv", "utf8"));
  const labels = readLabels(parseCsv(readFileSync("v2b-labels.csv", "utf8")));
  const missing = items.filter((it) => !labels.has(it.item)).map((it) => it.item);
  if (missing.length) throw new Error(`no label for items ${missing.join(", ")}`);
  // v2-audit-result.csv has CRLF line ends, which ../validity-study/csv.mjs does not strip.
  const c = consistency(items, labels, parseCsv(readFileSync("v2-audit-result.csv", "utf8").replace(/\r\n/g, "\n")));
  const flat = (ps) => ps.flatMap((p) => [p.refactor, p.control].map((r) => ({ pair: p.pair, ...r })));
  const primary = pairs(keep(candidates, items, labels, false), rng(SEED));
  const all = pairs(keep(candidates, items, labels, true), rng(SEED));
  writeFileSync("v2b-pairs.csv", formatCsv(flat(primary)));
  writeFileSync("v2b-pairs-all.csv", formatCsv(flat(all)));
  const y = (audited) => items.filter((it) => it.audited === audited && labels.get(it.item) === "Y").length;
  const md = [
    "# V2b labels",
    "",
    `- Y: ${y("0")} of ${items.filter((it) => it.audited === "0").length} unaudited items; ${y("1")} of 40 V2-audited items.`,
    `- Labeller consistency with the V2 audit: ${c.same}/${c.n} (${(c.share * 100).toFixed(1)}%), threshold ${CONSISTENCY * 100}% → ${c.share >= CONSISTENCY ? "labels used" : "labels not trusted: V2b stops"}.`,
    `- Primary pairs (unaudited Y, matched): ${primary.length} → ${primary.length >= MIN_PAIRS ? "enough" : `below ${MIN_PAIRS}: V2b stops`}.`,
    `- Sensitivity pairs (all Y): ${all.length}.`,
    "",
  ].join("\n");
  writeFileSync("v2b-labels-summary.md", md);
  console.log(md);
}
