// A minimal GitHub REST client. The fetch function is passed in, so the steps run against a fake
// in tests and against api.github.com with GITHUB_TOKEN for real.
import { StudyError } from "./errors.mjs";

/** @typedef {(path: string) => Promise<any>} GitHubGet */

/** A GET function bound to `token`; any status but 200 throws a StudyError naming it. */
export function githubClient(token, fetcher = fetch) {
  if (!token) throw new StudyError("GitHub", "set GITHUB_TOKEN (a read-only token is enough)");
  return async (path) => {
    const res = await fetcher(`https://api.github.com${path}`, {
      headers: { authorization: `Bearer ${token}`, accept: "application/vnd.github+json", "user-agent": "mergegrade-validity-study" },
    });
    if (res.status !== 200) throw new StudyError("GitHub", `${res.status} for ${path}`);
    return res.json();
  };
}

/** Every item of a paged list: asks page after page until one comes back short. */
export async function allPages(get, path, perPage = 100) {
  const items = [];
  for (let page = 1; ; page++) {
    const batch = await get(`${path}${path.includes("?") ? "&" : "?"}per_page=${perPage}&page=${page}`);
    if (!Array.isArray(batch)) throw new StudyError("GitHub", `expected a list from ${path}`);
    items.push(...batch);
    if (batch.length < perPage) return items;
  }
}
