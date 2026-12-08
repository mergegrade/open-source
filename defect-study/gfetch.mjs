// File contents at a commit, and a commit's first parent, through the GitHub API, cached under
// g-cache/ (gitignored) so G2 and G3 builds rerun without new calls.
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";

const CACHE = "g-cache";

function cached(key, make) {
  const path = join(CACHE, key.replace(/[^\w.@-]+/g, "_"));
  if (existsSync(path)) return Promise.resolve(JSON.parse(readFileSync(path, "utf8")));
  return make().then((value) => {
    mkdirSync(dirname(path), { recursive: true });
    writeFileSync(path, JSON.stringify(value));
    return value;
  });
}

/** A file's text at `ref`, or null when it is missing, binary or over the API's 1 MB limit. */
export const fileAt = (get, repo, ref, path) =>
  cached(`file-${repo}-${ref}-${path}`, async () => {
    const it = await get(`/repos/${repo}/contents/${path.split("/").map(encodeURIComponent).join("/")}?ref=${ref}`);
    if (!it || Array.isArray(it) || it.encoding !== "base64" || !it.content) return null;
    return Buffer.from(it.content, "base64").toString("utf8");
  });

/** A commit's first parent sha. */
export const parentOf = (get, repo, sha) =>
  cached(`parent-${repo}-${sha}`, async () => (await get(`/repos/${repo}/commits/${sha}`))?.parents?.[0]?.sha ?? null);

/** An issue's or pull request's title. */
export const issueTitle = (get, repo, number) =>
  cached(`issue-${repo}-${number}`, async () => (await get(`/repos/${repo}/issues/${number}`))?.title ?? null);
