// E7's report, pure: unit rows as numbers, the preregistered estimates and their reading.
import { didRatio } from "./did.mjs";
import { WINDOWS } from "./e7.mjs";

const days = ([from, to]) => to - from;

/** e7-units.csv rows as units with counts and exposures (lines x days) per window. Events
 *  without a control left are dropped: they cannot be compared. */
export function toUnits(rows) {
  const units = rows.map((r) => ({
    event: r.event,
    split: r.group === "split",
    ...Object.fromEntries(
      Object.entries(WINDOWS).map(([n, w]) => [n, { fixes: Number(r[`${n}Fixes`]), commits: Number(r[`${n}Commits`]), exposure: Number(n.startsWith("pre") ? r.linesPre : r.linesPost) * days(w) }]),
    ),
  }));
  const withControls = new Set(units.filter((u) => !u.split).map((u) => u.event));
  return units.filter((u) => withControls.has(u.event));
}

const fmt = (e) => (e ? `${e.ratio.toFixed(2)} (${e.low.toFixed(2)}–${e.high.toFixed(2)}), p ${e.p.toFixed(3)}` : "not estimable");

/** The preregistered reading of the main estimate and the pre-trend check. */
export function reading(main, trend, events) {
  if (events < 30) return "stop: fewer than 30 splits, no conclusion";
  if (trend && trend.p < 0.05) return "stop: trends before the split differ, no conclusion";
  if (main && main.high < 1 && main.ratio <= 0.75) return "supported: splitting long files reduced defect fixes";
  if (main && main.low <= 1 && main.high < 1.1) return "null: file length itself is not shown to cause defects";
  return "inconclusive";
}

export function e7Markdown(units) {
  const events = new Set(units.map((u) => u.event)).size;
  const main = didRatio(units, "pre", "post");
  const trend = didRatio(units, "pre2", "pre");
  const early = didRatio(units, "pre", "early");
  const activity = didRatio(units, "pre", "post", { count: "commits" });
  return [
    "# E7: does splitting a long file reduce defect fixes?",
    "",
    `Splits with controls: ${events}; units: ${units.length}.`,
    "",
    "| Estimate (split vs control, rate ratio, 95% CI by event bootstrap) | Value |",
    "| --- | --- |",
    `| ★ Defect fixes, 180 days before vs days 31–210 after | ${fmt(main)} |`,
    `| Pre-trend check: days 361–181 before vs 180 before | ${fmt(trend)} |`,
    `| First 30 days after (aftermath, reported only) | ${fmt(early)} |`,
    `| All commits, before vs after (activity) | ${fmt(activity)} |`,
    "",
    `Preregistered reading: ${reading(main, trend, events)}.`,
    "",
  ].join("\n");
}
