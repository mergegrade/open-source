// S2 run script's pure parts (PREREGISTRATION-S2.md, "The new arms" and "The export comparison").
// Tested in s2-lib.test.mjs.
import { S_FIRST_LINE } from "./r6-lib.mjs";

/** GT's first paragraph, one line in the prompt. */
export const GT_FIRST_LINE = "Clean up the files below thoroughly, so that the next change to them is easy to make. Restructure wherever it helps: split long functions, extract helpers or modules, rename, and remove duplication. Do not change their behaviour.";

/** The first paragraph of an arm whose cleanup is asked for by a plain instruction. */
export const PLAIN = { G: S_FIRST_LINE, GT: GT_FIRST_LINE };

/** The targets that C's cleanup prompt of the same task has a section for, in the task's order. */
export function promptedFiles(targets, fixPromptText) {
  const lines = fixPromptText.split("\n");
  return targets.filter((path) => lines.some((line) => line.startsWith(`${path} (`)));
}

/** The prompt of G or GT: first paragraph, the file paths, the footer C had. */
export const plainPrompt = (arm, files, footer) => [PLAIN[arm], "", ...files, "", footer].join("\n");

/** Agent cost at list price of finished rows, cleanup and task. */
export const agentCost = (rows) => rows.reduce((sum, r) => sum + (Number(r.cost_usd) || 0) + (Number(r.cleanup_cost_usd) || 0), 0);

/** The set-up fields of `now` that differ from S1's, as "field: was → is". */
export function setupDifferences(was, now, ignored = ["date", "engine_cap_usd"]) {
  return [...new Set([...Object.keys(was), ...Object.keys(now)])].filter((k) => !ignored.includes(k) && was[k] !== now[k]).map((k) => `${k}: ${was[k]} → ${now[k]}`);
}

export const KEPT_COLUMNS = ["set", "task", "arm", "status", "files", "exports_base", "exports_same", "exports_removed", "exports_changed", "exports_unverified",
  "removed_names", "changed_names", "unverified_names", "not_compared", "ms"];

/** One keptSurface answer as the cells of s2-kept.csv; its name lists are as returned (capped). */
export function keptCells(kept) {
  const sum = (of) => kept.exports.reduce((n, file) => n + of(file), 0);
  const names = (list) => kept.exports.flatMap((file) => file[list].names.map((name) => `${file.path}:${name}`)).join(" ");
  return {
    status: "ok", files: kept.exports.length, exports_base: sum((f) => f.base), exports_same: sum((f) => f.same),
    exports_removed: sum((f) => f.removed.count), exports_changed: sum((f) => f.changed.count), exports_unverified: sum((f) => f.unverified.count),
    removed_names: names("removed"), changed_names: names("changed"), unverified_names: names("unverified"), not_compared: kept.notCompared.length, ms: kept.ms,
  };
}
