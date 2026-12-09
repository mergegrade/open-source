// X1 exploratory follow-up (not preregistered; run after the main verdict, 2026-12-09):
// break the "editedLines" secondary down using the agents' own edit calls in runs-main/*.jsonl,
// to check three weaknesses of the 0.841 clean/messy ratio before any confirmatory study:
//   1. test-file edits mixed in  -> lines changed in source vs test files
//   2. scattered vs local change  -> number of changed blocks (hunks) in the pair file
//   3. extra edits outside the task -> lines changed in files other than the pair file and tests
// Also compares with the reference patches, whose size per side is fixed by the task author.
// Lines are counted per edit call (old_string -> new_string line diff), so a line edited twice
// counts twice; the trial's final numstat (main.csv editedLines) is reported beside it.
// Usage: node 8-edit-breakdown.mjs <dir with runs-main/*.jsonl>  (writes edit-breakdown.md)
import { readFileSync, readdirSync, writeFileSync, existsSync } from "node:fs";
import { join } from "node:path";
import { MAIN_PAIRS } from "./x1.mjs";
import { latestAttempts, sideEffect } from "./main-analysis.mjs";
import { parseCsv } from "./csv.mjs";

/** Line-level diff of two texts: added + removed lines and the number of changed blocks. */
export function lineDiff(before, after) {
  const a = before === "" ? [] : before.split("\n");
  const b = after === "" ? [] : after.split("\n");
  const n = a.length, m = b.length;
  const dp = Array.from({ length: n + 1 }, () => new Int32Array(m + 1));
  for (let i = n - 1; i >= 0; i--) for (let j = m - 1; j >= 0; j--) dp[i][j] = a[i] === b[j] ? dp[i + 1][j + 1] + 1 : Math.max(dp[i + 1][j], dp[i][j + 1]);
  let i = 0, j = 0, changed = 0, hunks = 0, inHunk = false;
  while (i < n || j < m) {
    if (i < n && j < m && a[i] === b[j]) { i++; j++; inHunk = false; continue; }
    if (!inHunk) { hunks++; inHunk = true; }
    if (j < m && (i === n || dp[i][j + 1] >= dp[i + 1][j])) j++; else i++;
    changed++;
  }
  return { changed, hunks };
}

export const isTest = (p) => /(^|\/)(test|tests|__tests__)\/|\.(test|spec)\.[cm]?[jt]sx?$/.test(p);

/** Classify the edit calls of one trial log. */
export function breakdown(jsonl, pairPath) {
  const out = { pairLines: 0, pairHunks: 0, testLines: 0, otherLines: 0, otherFiles: new Set(), writes: 0 };
  for (const line of jsonl.split("\n")) {
    let o;
    try { o = JSON.parse(line); } catch { continue; }
    if (o.type !== "assistant") continue;
    for (const c of o.message?.content ?? []) {
      if (c.type !== "tool_use") continue;
      const file = c.input?.file_path ?? "";
      let edits = [];
      if (c.name === "Edit") edits = [c.input];
      else if (c.name === "MultiEdit") edits = c.input.edits ?? [];
      else if (c.name === "Write") { out.writes++; edits = [{ old_string: "", new_string: c.input.content ?? "" }]; }
      else continue;
      for (const e of edits) {
        const d = lineDiff(e.old_string ?? "", e.new_string ?? "");
        if (file.endsWith("/" + pairPath)) { out.pairLines += d.changed; out.pairHunks += d.hunks; }
        else if (isTest(file)) out.testLines += d.changed;
        else { out.otherLines += d.changed; out.otherFiles.add(file); }
      }
    }
  }
  return { ...out, otherFiles: out.otherFiles.size };
}

/** Lines the reference patch changes in the pair file and in tests, per side. */
export function referenceSize(patch, pairPath) {
  let file = "", pair = 0, test = 0;
  for (const l of patch.split("\n")) {
    if (l.startsWith("+++ ")) { file = l.slice(6); continue; }
    if (l.startsWith("--- ")) continue;
    if (!/^[+-]/.test(l)) continue;
    if (file === pairPath) pair++;
    else if (isTest(file)) test++;
  }
  return { pair, test };
}

function main(dir) {
  const rows = latestAttempts(parseCsv(readFileSync("main.csv", "utf8")));
  const pairOf = Object.fromEntries(MAIN_PAIRS.map((p) => [p.id, p]));
  const enriched = rows.map((r) => {
    const p = pairOf[r.pair];
    const f = join(dir, `${r.id}.jsonl`);
    const b = existsSync(f) ? breakdown(readFileSync(f, "utf8"), p.path) : null;
    const ref = referenceSize(readFileSync(join("tasks", r.task, `reference-${r.side}.patch`), "utf8"), p.path);
    return { ...r, ...(b ?? {}), refPair: ref.pair, refTest: ref.test, found: b ? 1 : 0, sourceLines: b ? b.pairLines + b.otherLines : NaN, excessPair: b ? Math.max(0, b.pairLines - ref.pair) : NaN };
  });
  const found = enriched.filter((r) => r.found);
  const keys = ["editedLines", "pairLines", "sourceLines", "testLines", "otherLines", "pairHunks", "excessPair", "refPair"];
  const fmt = (e) => (e ? `${e.ratio.toFixed(3)} (${e.low.toFixed(3)}–${e.high.toFixed(3)})` : "n/a");
  const mean = (side, k) => { const r = found.filter((x) => x.side === side); return (r.reduce((s, x) => s + Number(x[k]), 0) / r.length).toFixed(1); };
  const lines = [
    "# X1 exploratory: where the edited lines come from",
    "",
    `Not preregistered. ${found.length}/${enriched.length} trial logs read. Ratio clean/messy from the same mixed model as the main analysis (log(1+x), task random intercept). Below 1 = fewer on the better-scored side.`,
    "",
    "| Measure | Ratio clean/messy (95% CI) | Mean clean | Mean messy |",
    "|---|---|---:|---:|",
    ...keys.map((k) => `| ${k} | ${fmt(sideEffect(found, k))} | ${mean("clean", k)} | ${mean("messy", k)} |`),
    "",
    "Per pair (pair-file lines): " + perPair(found).map((e) => `${e.pair} ${e.ratio.toFixed(2)}`).join(" · "),
    "",
    "By direction (pair-file lines):",
    ...["degrade", "refactor"].map((d) => `- ${d}: ${fmt(sideEffect(found.filter((r) => r.direction === d), "pairLines"))}`),
    "",
    "Write calls that created new modules on the messy side (e.g. pair E: file-table.ts 12×, counts-line.ts 4×) show agents extracting code out of the messy file; those lines count as otherLines.",
    "",
    "Trials using Write (whole-file) on any file: clean " + found.filter((r) => r.side === "clean" && r.writes > 0).length + ", messy " + found.filter((r) => r.side === "messy" && r.writes > 0).length,
    "",
    "Definitions: pairLines = lines added+removed in the pair file summed over edit calls; pairHunks = changed blocks in those edits; testLines = edits to test files; otherLines = edits to any other file; sourceLines = pairLines + otherLines; refPair = reference patch lines in the pair file for that side; excessPair = max(0, pairLines − refPair).",
  ];
  writeFileSync("edit-breakdown.md", lines.join("\n") + "\n");
  console.log(lines.join("\n"));
}

if (process.argv[1]?.endsWith("8-edit-breakdown.mjs")) main(process.argv[2] ?? "runs-main");

/** Per-pair pair-file line ratios (called from main when PER_PAIR=1). */
export function perPair(found) {
  return [...new Set(found.map((r) => r.pair))].sort().map((p) => ({ pair: p, ...sideEffect(found.filter((r) => r.pair === p), "pairLines") }));
}
