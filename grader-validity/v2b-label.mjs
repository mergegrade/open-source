// V2b step 1 (V2B-PREREGISTRATION.md): every refactor candidate of V2 (v2-candidates.csv), in a
// seeded order, split into batches of 40 for the independent labeller (Aside, run by the user).
// The 40 items already audited in V2 are mixed in, unmarked, to check the labeller's consistency.
//   node v2b-label.mjs <clones-dir>   → v2b-items.csv, v2b-label-batch{1..6}-prompt.md
import { execFileSync } from "node:child_process";
import { readFileSync, writeFileSync } from "node:fs";
import { formatCsv, parseCsv } from "../validity-study/csv.mjs";
import { rng, SEED } from "./sample.mjs";

const BATCH = 40;
const MAX_DIFF_LINES = 160;

export function shuffle(rows, random) {
  const out = [...rows];
  for (let i = out.length - 1; i > 0; i--) {
    const j = Math.floor(random() * (i + 1));
    [out[i], out[j]] = [out[j], out[i]];
  }
  return out;
}

const key = (r) => `${r.repo}@${r.sha}:${r.path}`;

/** Refactor candidates in seeded order, numbered, with whether V2 already audited them. */
export function items(candidates, audited) {
  const done = new Set(audited.map(key));
  const refactors = shuffle(candidates.filter((r) => r.group === "refactor"), rng(SEED + 1));
  return refactors.map((r, i) => ({ item: String(i + 1), batch: String(Math.floor(i / BATCH) + 1), audited: done.has(key(r)) ? "1" : "0", repo: r.repo, sha: r.sha, parent: r.parent, path: r.path, subject: r.subject }));
}

export function cut(diff) {
  const lines = diff.trimEnd().split("\n");
  if (lines.length <= MAX_DIFF_LINES) return lines.join("\n");
  return `${lines.slice(0, MAX_DIFF_LINES).join("\n")}\n(diff cut at ${MAX_DIFF_LINES} lines)`;
}

export const HEADER = (n, total) => `# V2b labels, batch ${n}: ${total} 'refactor' file changes

You are reviewing commits from open-source projects. For each item below, read the commit subject and the diff of one file, then decide:

**Is this a change that keeps the program's behaviour and aims at clearer or simpler code?**

- Answer **Y** if the change is a behaviour-preserving restructuring, renaming, simplification, deduplication or clean-up of this file.
- Answer **N** if it adds or removes a feature, fixes a bug, changes output, API or behaviour, or is mainly something else (dependency bump, formatting only, moving code to another file without improving it).
- Judge only from what you see. If the diff is cut, judge from the visible part.

Reply with a table only: \`| item | Y/N | one-line reason |\`, one row per item, all ${total} rows. Use the item numbers as written.
`;

function prompt(batch, diffOf) {
  const parts = [HEADER(batch[0].batch, batch.length)];
  for (const it of batch) {
    parts.push(`## Item ${it.item}\n\nCommit subject: ${it.subject}\nFile: \`${it.path}\` (${it.repo})\n\n\`\`\`diff\n${cut(diffOf(it))}\n\`\`\`\n`);
  }
  return parts.join("\n");
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const clones = process.argv[2] ?? "/home/user/v2clones";
  const list = items(parseCsv(readFileSync("v2-candidates.csv", "utf8")), parseCsv(readFileSync("v2-audit.csv", "utf8")));
  const diffOf = (it) => execFileSync("git", ["-C", `${clones}/${it.repo.replace("/", "_")}`, "diff", "-U2", it.parent, it.sha, "--", it.path], { encoding: "utf8", maxBuffer: 64 << 20 });
  writeFileSync("v2b-items.csv", formatCsv(list));
  const batches = [...new Set(list.map((it) => it.batch))];
  for (const b of batches) writeFileSync(`v2b-label-batch${b}-prompt.md`, prompt(list.filter((it) => it.batch === b), diffOf));
  console.log(`${list.length} items (${list.filter((it) => it.audited === "1").length} audited in V2) in ${batches.length} batches`);
}
