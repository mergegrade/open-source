// Shared helpers for the study scripts: CSV in and out, the GitHub REST client, and the fixed
// study dates. Node 18+, no dependencies.
import { readFileSync, writeFileSync } from "node:fs";

/** Files are graded as they were on this day; outcomes are counted for the 90 days after it. */
export const AS_OF = "2026-06-01T00:00:00Z";
export const OUTCOME_DAYS = 90;
export const OUTCOME_END = new Date(Date.parse(AS_OF) + OUTCOME_DAYS * 86_400_000).toISOString();

/** A commit counts as a defect fix when its message says fix, bug or revert as a word. Kept
 *  deliberately simple and published, so anyone can re-run it or swap in a stricter rule. */
export const FIX_MESSAGE = /\b(fix(e[sd])?|bug(s|fix)?|revert(s|ed)?|hotfix)\b/i;

/** The repositories in repos.txt, skipping comments and blank lines. */
export function readRepos(path = new URL("./repos.txt", import.meta.url)) {
  return readFileSync(path, "utf8")
    .split("\n")
    .map((l) => l.trim())
    .filter((l) => l && !l.startsWith("#"));
}

const quote = (v) => (/[",\n]/.test(String(v)) ? `"${String(v).replaceAll('"', '""')}"` : String(v));

/** Writes rows (objects with the same keys) as CSV with a header line. */
export function writeCsv(path, rows) {
  if (!rows.length) throw new Error(`no rows to write to ${path}`);
  const keys = Object.keys(rows[0]);
  writeFileSync(path, [keys.join(","), ...rows.map((r) => keys.map((k) => quote(r[k] ?? "")).join(","))].join("\n") + "\n");
}

/** Reads a CSV this study wrote (quoted fields allowed, no newlines inside fields). */
export function readCsv(path) {
  const [head, ...lines] = readFileSync(path, "utf8").trim().split("\n");
  const split = (line) => [...line.matchAll(/("([^"]|"")*"|[^,]*)(,|$)/g)].slice(0, -1).map((m) => m[1].replace(/^"|"$/g, "").replaceAll('""', '"'));
  const keys = split(head);
  return lines.map((l) => Object.fromEntries(split(l).map((v, i) => [keys[i], v])));
}

/** GET on the GitHub REST API with GITHUB_TOKEN; throws with the status on anything but 200. */
export async function github(path) {
  const token = process.env.GITHUB_TOKEN;
  if (!token) throw new Error("set GITHUB_TOKEN (a read-only token is enough)");
  const res = await fetch(`https://api.github.com${path}`, {
    headers: { authorization: `Bearer ${token}`, accept: "application/vnd.github+json", "user-agent": "mergegrade-validity-study" },
  });
  if (!res.ok) throw new Error(`GitHub ${res.status} for ${path}`);
  return res.json();
}
