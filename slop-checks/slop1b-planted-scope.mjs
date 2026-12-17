// Step 0 of check 1b: which of run 1's planted copies are in scope for each threshold set.
// Run 1 planted any top-level function of 8 to 40 lines from any source (SLOP1-PREREGISTRATION.md); check 1b
// (like run 2 and run 3) leaves out standalone paths and cannot find a block under the set's token minimum.
// For each run-1 seed, the origin is read at the PR head (blobless clone, as the runners do) and the planted
// function rebuilt the same way. Writes slop1b-dev-planted-scope.csv.
import { rmSync, writeFileSync } from "node:fs";
import { countTokens, git, openRepo, prCommits, readCsv } from "./slop1-run.mjs";
import { firstFunction } from "./slop1-later.mjs";
import { isStandalone } from "../../mergegrade-analyzer/src/new-clones.mjs";

const heads = new Map(readCsv("slop1-prs.csv").map((r) => [`${r.repo}#${r.pr}`, r.head]));
const rows = [["run", "repo", "pr", "target", "origin", "lines", "tokens", "standalone"]];
for (const s of readCsv("slop1-seeded.csv").filter((r) => r.variant === "exact" && r.status === "ok")) {
  const fam = s.origin.endsWith(".py") ? "py" : "js";
  const dir = await openRepo(s.repo);
  let text;
  try {
    const { head } = await prCommits(dir, s.pr);
    if (head !== heads.get(`${s.repo}#${s.pr}`)) throw new Error(`head moved: ${s.repo}#${s.pr}`);
    text = await git(dir, ["show", `${head}:${s.origin}`]);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
  const fn = firstFunction(text, fam);
  rows.push(["1", s.repo, s.pr, s.target, s.origin, fn ? fn.size : "", fn ? countTokens(fn.text, fam) : "", isStandalone(s.origin) || isStandalone(s.target) ? 1 : 0]);
}
writeFileSync(new URL("./slop1b-dev-planted-scope.csv", import.meta.url), rows.map((r) => r.join(",")).join("\n") + "\n");
console.log(rows.length - 1, "seeds");
