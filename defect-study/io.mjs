// The defect study's I/O helpers: a GitHub GET that waits out the rate limit, and JSON-lines
// files that let a long step stop and resume where it left off.
import { appendFileSync, existsSync, readFileSync } from "node:fs";
import { StudyError } from "../validity-study/errors.mjs";

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

/** Milliseconds until the rate limit resets, when the response says it ran out; else 0. */
export function rateLimitWait(status, headers, now = Date.now()) {
  if (status !== 403 && status !== 429) return 0;
  if (headers.get("x-ratelimit-remaining") !== "0" && !headers.get("retry-after")) return 0;
  const retry = Number(headers.get("retry-after"));
  if (retry > 0) return retry * 1000;
  return Math.max(1000, Number(headers.get("x-ratelimit-reset")) * 1000 - now + 1000);
}

/** A GET bound to `token`. 404 returns null (a path or commit that is gone); a spent rate limit
 *  waits and retries; any other status but 200 throws. */
export function github(token, fetcher = fetch, wait = sleep) {
  if (!token) throw new StudyError("GitHub", "set GITHUB_TOKEN (for example GITHUB_TOKEN=$(gh auth token))");
  const headers = { authorization: `Bearer ${token}`, accept: "application/vnd.github+json", "user-agent": "mergegrade-defect-study" };
  return async function get(path) {
    for (;;) {
      const res = await fetcher(`https://api.github.com${path}`, { headers });
      const pause = rateLimitWait(res.status, res.headers);
      if (pause > 0) {
        console.log(`rate limit: waiting ${Math.round(pause / 60000)} min`);
        await wait(pause);
        continue;
      }
      if (res.status === 404) return null;
      if (res.status !== 200) throw new StudyError("GitHub", `${res.status} for ${path}`);
      return res.json();
    }
  };
}

/** Every item of a paged list, up to `limit` items. */
export async function pages(get, path, limit = 1000) {
  const items = [];
  for (let page = 1; items.length < limit; page++) {
    const batch = (await get(`${path}${path.includes("?") ? "&" : "?"}per_page=100&page=${page}`)) ?? [];
    items.push(...batch);
    if (batch.length < 100) break;
  }
  return items.slice(0, limit);
}

/** The objects of a JSON-lines file, or none when it does not exist yet. */
export const readLines = (path) =>
  existsSync(path) ? readFileSync(path, "utf8").split("\n").filter(Boolean).map((l) => JSON.parse(l)) : [];

export const appendLine = (path, value) => appendFileSync(path, JSON.stringify(value) + "\n");
