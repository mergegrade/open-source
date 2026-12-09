// V4 Amendment 1: keep only the first PER_REPO (25) PRs of each repository already mined with the
// old cap of 40, in the order they were kept (newest updated first), and drop their files and
// comments. Run once, before any comment is labelled or file scored.
//   node v4-trim.mjs
import { readFileSync, writeFileSync } from "node:fs";
import { PER_REPO } from "./v4-mine.mjs";

/** CSV lines (header first) → the header plus, per repository (first field), the first `cap` rows. */
export function firstPerRepo(lines, cap) {
  const seen = new Map();
  return [lines[0], ...lines.slice(1).filter((l) => {
    const repo = l.split(",")[0];
    seen.set(repo, (seen.get(repo) ?? 0) + 1);
    return seen.get(repo) <= cap;
  })];
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const prs = firstPerRepo(readFileSync("v4-prs.csv", "utf8").trimEnd().split("\n"), PER_REPO);
  const keep = new Set(prs.slice(1).map((l) => l.split(",").slice(0, 2).join("#")));
  const files = readFileSync("v4-files.csv", "utf8").trimEnd().split("\n");
  const keptFiles = [files[0], ...files.slice(1).filter((l) => keep.has(l.split(",").slice(0, 2).join("#")))];
  const comments = readFileSync("v4-comments.jsonl", "utf8").trim().split("\n").filter((l) => l && keep.has(`${JSON.parse(l).repo}#${JSON.parse(l).pr}`));
  writeFileSync("v4-prs.csv", prs.join("\n") + "\n");
  writeFileSync("v4-files.csv", keptFiles.join("\n") + "\n");
  writeFileSync("v4-comments.jsonl", comments.join("\n") + "\n");
  console.log(`kept ${prs.length - 1} PRs, ${keptFiles.length - 1} files, ${comments.length} comments`);
}
