// Fetches the sources a CSV names (columns repo, sha, path; optional id) from
// raw.githubusercontent.com into work/<dir>/, one at a time; files already there are kept.
//   node fetch.mjs sample.csv src          (V1: names files by id)
//   node fetch.mjs m2                      (V5: every M2 file, named by repo and path)
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { parseCsv } from "../validity-study/csv.mjs";

export const fileName = (row) => (row.id ? `${row.id}${row.path.match(/\.[^./]+$/)[0]}` : `${row.repo}/${row.path}`.replaceAll("/", "__"));

/** The M2 files with the commit each was scored at. */
export function m2Rows(commits, blobs) {
  const sha = new Map(commits.map((c) => [c.repo, c.sha]));
  return blobs.map((b) => ({ repo: b.repo, sha: sha.get(b.repo), path: b.path }));
}

async function fetchAll(rows, dir, fetcher = fetch) {
  mkdirSync(dir, { recursive: true });
  let fetched = 0;
  for (const row of rows) {
    const target = `${dir}/${fileName(row)}`;
    if (existsSync(target)) continue;
    const res = await fetcher(`https://raw.githubusercontent.com/${row.repo}/${row.sha}/${row.path}`);
    if (!res.ok) throw new Error(`${res.status} fetching ${row.repo}/${row.path}`);
    writeFileSync(target, await res.text());
    fetched++;
  }
  return fetched;
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const study = (f) => parseCsv(readFileSync(new URL(`../validity-study/${f}`, import.meta.url), "utf8"));
  const [what, dir] = process.argv.slice(2);
  const rows = what === "m2" ? m2Rows(study("commits.csv"), study("blobs.csv")) : parseCsv(readFileSync(what, "utf8"));
  const n = await fetchAll(rows, `work/${what === "m2" ? "m2" : dir}`);
  console.log(`fetched ${n} of ${rows.length}`);
}
