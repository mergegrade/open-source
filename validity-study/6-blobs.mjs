// M2b step 6: the git blob of every graded file at its study commit, so the cached criterion
// judgments (keyed by blob) can be found. Writes blobs.csv (repo, path, blob).
//   GITHUB_TOKEN=... node 6-blobs.mjs
import { readCsv, writeCsv } from "./csv.mjs";
import { StudyError } from "./errors.mjs";
import { githubClient } from "./github.mjs";
import { runIfMain } from "./main.mjs";

/** Each scored file's blob sha. A tree too big for one answer is truncated by GitHub; files missing
 *  from it are then asked for one by one through the contents API. */
export async function resolveBlobs(get, scores) {
  const rows = [];
  const commits = new Map();
  for (const f of scores) commits.set(`${f.repo}@${f.sha}`, [...(commits.get(`${f.repo}@${f.sha}`) ?? []), f]);
  for (const [key, files] of commits) {
    const { repo, sha } = files[0];
    const tree = await get(`/repos/${repo}/git/trees/${sha}?recursive=1`);
    const blobOf = new Map(tree.tree.filter((e) => e.type === "blob").map((e) => [e.path, e.sha]));
    for (const f of files) {
      const blob = blobOf.get(f.path) ?? (tree.truncated ? (await get(`/repos/${repo}/contents/${encodeURIComponent(f.path).replaceAll("%2F", "/")}?ref=${sha}`)).sha : undefined);
      if (!blob) throw new StudyError(key, `${f.path} is not in the tree`);
      rows.push({ repo, path: f.path, blob });
    }
  }
  return rows;
}

runIfMain(import.meta.url, async () => {
  const rows = await resolveBlobs(githubClient(process.env.GITHUB_TOKEN), readCsv("scores.csv"));
  writeCsv("blobs.csv", rows);
  console.log(`blobs.csv: ${rows.length} files`);
});
