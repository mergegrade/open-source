// H4 step 12: reads each graded file's source at its study commit (by blob, from blobs.csv) and
// counts exception-handling anti-patterns. Writes patterns.csv; the source itself is not kept.
//   GITHUB_TOKEN=... node 12-patterns.mjs
import { readCsv, writeCsv } from "./csv.mjs";
import { githubClient } from "./github.mjs";
import { runIfMain } from "./main.mjs";
import { countPatterns } from "./patterns.mjs";

export async function collectPatterns(get, blobs) {
  const sources = new Map();
  const rows = [];
  for (const b of blobs) {
    if (!sources.has(b.blob)) {
      const blob = await get(`/repos/${b.repo}/git/blobs/${b.blob}`);
      sources.set(b.blob, Buffer.from(blob.content, blob.encoding === "base64" ? "base64" : "utf8").toString("utf8"));
    }
    rows.push({ repo: b.repo, path: b.path, ...countPatterns(b.path, sources.get(b.blob)) });
  }
  return rows;
}

runIfMain(import.meta.url, async () => {
  const rows = await collectPatterns(githubClient(process.env.GITHUB_TOKEN), readCsv("blobs.csv"));
  writeCsv("patterns.csv", rows);
  console.log(`patterns.csv: ${rows.length} files, ${rows.filter((r) => r.dummy > 0).length} with an empty handler`);
});
