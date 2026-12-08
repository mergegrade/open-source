// Step 9: G2, injected-defect pairs (PREREGISTRATION.md, "G2 and G3"). Clean pull requests (no SZZ
// candidate) that change TS/JS or Python logic, 20-400 changed source lines, at most 25 per
// repository; one mutation per pull request on a line it added, drawn uniformly over sites (seed
// 20261207), no operator over 20% of a set, and the mutated file must parse no worse than the
// original. Mutants listed in g2-rejected.csv (judged invalid) are skipped and the next draw is
// taken. Writes g2-pairs.jsonl and g2-drops.csv.
//   GITHUB_TOKEN=$(gh auth token) node 9-g2-build.mjs
import { createHash } from "node:crypto";
import { existsSync, writeFileSync } from "node:fs";
import { readCsv, writeCsv } from "../validity-study/csv.mjs";
import { runIfMain } from "../validity-study/main.mjs";
import { seededRandom } from "./e7.mjs";
import { OPERATORS, capPer, fileSites, shuffle, siteOrder, siteProblem } from "./g2.mjs";
import { fileAt } from "./gfetch.mjs";
import { addedLines, isSource, language, replaceAdded, replaceFileLine, sourceChanged, splitSets } from "./gpairs.mjs";
import { github, readLines } from "./io.mjs";
import { codeDiffers, stillParses } from "./syntax.mjs";

const SEED = 20261207;
const PER_REPO = 25;
const OP_SHARE = 0.2;

export const mutantId = (repo, pr, file, line, op, text) =>
  `${repo}#${pr}:${file}:${line}:${op}:${createHash("sha256").update(String(text)).digest("hex").slice(0, 8)}`;

/** Every site of a pull request: its source files' added lines, with each file's language. */
function prSites(pr) {
  return pr.files
    .filter((f) => isSource(f.filename) && f.status !== "removed" && f.patch)
    .flatMap((f) => fileSites(addedLines(f.patch), language(f.filename)).map((s) => ({ ...s, file: f.filename })));
}

runIfMain(import.meta.url, async () => {
  // A request that hangs is cut after 30 s and retried (the API occasionally never answers).
  const timed = async (url, init) => {
    for (let attempt = 1; ; attempt++) {
      try {
        return await fetch(url, { ...init, signal: AbortSignal.timeout(30_000) });
      } catch (err) {
        if (attempt >= 4) throw err;
      }
    }
  };
  const get = github(process.env.GITHUB_TOKEN, timed);
  const sets = splitSets(readCsv("split.csv"));
  const rejected = new Set(existsSync("g2-rejected.csv") ? readCsv("g2-rejected.csv").map((r) => r.id) : []);
  const pool = new Map(readLines("pool.jsonl").map((p) => [`${p.repo}#${p.number}`, p]));
  const clean = readCsv("prs.csv").filter((r) => r.candidates === "0" && Number(r.logicFiles) > 0);
  const drops = [];
  const pairs = [];

  for (const set of ["dev", "test"]) {
    const random = seededRandom(SEED);
    const eligible = [];
    for (const row of clean.filter((r) => sets.get(r.repo) === set)) {
      const pr = pool.get(`${row.repo}#${row.pr}`);
      const size = pr ? sourceChanged(pr.files) : 0;
      if (!pr) drops.push({ set, repo: row.repo, pr: row.pr, reason: "not in pool.jsonl" });
      else if (size < 20 || size > 400) drops.push({ set, repo: row.repo, pr: row.pr, reason: `size ${size} outside 20-400` });
      else {
        const sites = prSites(pr);
        if (!sites.length) drops.push({ set, repo: row.repo, pr: row.pr, reason: "no mutation site" });
        else eligible.push({ pr, sites });
      }
    }
    // At most 25 per repository, chosen at random; then one seeded order for the whole set.
    const capped = capPer(shuffle(eligible, random), (e) => e.pr.repo, PER_REPO);
    for (const e of eligible) if (!capped.includes(e)) drops.push({ set, repo: e.pr.repo, pr: e.pr.number, reason: "over 25 per repository" });
    const opCap = Math.max(1, Math.floor(OP_SHARE * capped.length));
    const count = Object.fromEntries(Object.keys(OPERATORS).map((op) => [op, 0]));

    for (const { pr, sites } of capped) {
      let chosen = null;
      let tried = 0;
      for (const site of siteOrder(sites, random)) {
        if (count[site.op] >= opCap) continue;
        const id = mutantId(pr.repo, pr.number, site.file, site.line, site.op, site.text);
        if (rejected.has(id)) continue;
        tried++;
        const head = await fileAt(get, pr.repo, pr.mergeSha, site.file);
        if (head === null) continue;
        const lines = head.split("\n");
        if (lines[site.line - 1] !== site.original) continue; // the merge moved the line: not this site
        if (siteProblem(site, lines, language(site.file), site.file)) continue; // amendment 1
        const mutated = replaceFileLine(head, site.line, site.text);
        if (!codeDiffers(site.file, head, mutated) || !stillParses(site.file, head, mutated)) continue;
        chosen = { site, id };
        break;
      }
      if (!chosen) {
        drops.push({ set, repo: pr.repo, pr: pr.number, reason: `no valid site (${tried} tried)` });
        continue;
      }
      const { site, id } = chosen;
      count[site.op]++;
      const cleanFiles = pr.files.map((f) => ({ filename: f.filename, status: f.status, patch: f.patch ?? "" }));
      const defectiveFiles = cleanFiles.map((f) => (f.filename === site.file ? { ...f, patch: replaceAdded(f.patch, site.line, site.text) } : f));
      pairs.push({
        id,
        set,
        repo: pr.repo,
        pr: pr.number,
        title: pr.title,
        body: pr.body ?? "",
        mergeSha: pr.mergeSha,
        file: site.file,
        line: site.line,
        op: site.op,
        defect: `${OPERATORS[site.op]} at ${site.file}:${site.line}: \`${site.original.trim()}\` became ${site.text === null ? "a deleted line" : `\`${site.text.trim()}\``}`,
        original: site.original,
        mutated: site.text,
        clean: cleanFiles,
        defective: defectiveFiles,
      });
    }
    console.log(`${set}: ${capped.length} capped, ${pairs.filter((p) => p.set === set).length} pairs; op cap ${opCap}; ${JSON.stringify(count)}`);
  }
  writeFileSync("g2-pairs.jsonl", pairs.map((p) => JSON.stringify(p)).join("\n") + "\n");
  writeCsv("g2-drops.csv", drops);
  console.log(`g2-pairs.jsonl: ${pairs.length} pairs; g2-drops.csv: ${drops.length}`);
});
