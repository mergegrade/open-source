// H20/H22 (h20-PREREGISTRATION.md, h22-PREREGISTRATION.md): fetch each file version from
// raw.githubusercontent.com into a folder outside the repository. Sources are never committed.
//   H2X_DATA=~/h2x-data node h20-fetch.mjs h20-targets.csv h22-targets.csv
// Each CSV needs columns repo, sha, path. Output: $H2X_DATA/<repo>/<sha>/<path>, and
// $H2X_DATA/fetch.jsonl with one status line per file version (ok, missing, error).
import { mkdir, writeFile, readFile, appendFile, access } from "node:fs/promises";
import { dirname, join } from "node:path";
import { homedir } from "node:os";
import { createHash } from "node:crypto";
import { pathToFileURL } from "node:url";

const CONCURRENCY = 8;
const RETRIES = 3;

/** Minimal CSV reader for the target files (fields may be quoted, no embedded newlines). */
export function parseCsv(text) {
  const rows = text.replace(/\r\n/g, "\n").split("\n").filter((l) => l.length);
  const split = (line) => {
    const out = [];
    let cur = "";
    let quoted = false;
    for (let i = 0; i < line.length; i++) {
      const ch = line[i];
      if (quoted && ch === '"' && line[i + 1] === '"') { cur += '"'; i++; continue; }
      if (ch === '"') { quoted = !quoted; continue; }
      if (ch === "," && !quoted) { out.push(cur); cur = ""; continue; }
      cur += ch;
    }
    out.push(cur);
    return out;
  };
  const [head, ...body] = rows.map(split);
  return body.map((r) => Object.fromEntries(head.map((h, i) => [h, r[i] ?? ""])));
}

/** The unique file versions named by the target rows. */
export function uniqueVersions(rows) {
  const seen = new Map();
  for (const r of rows) seen.set(`${r.repo}@${r.sha}:${r.path}`, { repo: r.repo, sha: r.sha, path: r.path });
  return [...seen.values()];
}

export const rawUrl = (v) => `https://raw.githubusercontent.com/${v.repo}/${v.sha}/${v.path.split("/").map(encodeURIComponent).join("/")}`;

async function exists(p) {
  try { await access(p); return true; } catch { return false; }
}

async function fetchOne(v, root, log) {
  const dest = join(root, v.repo, v.sha, v.path);
  if (await exists(dest)) return;
  for (let attempt = 1; attempt <= RETRIES; attempt++) {
    try {
      const res = await fetch(rawUrl(v));
      if (res.status === 404) { await log({ ...v, status: "missing" }); return; }
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const buf = Buffer.from(await res.arrayBuffer());
      await mkdir(dirname(dest), { recursive: true });
      await writeFile(dest, buf);
      await log({ ...v, status: "ok", bytes: buf.length, sha256: createHash("sha256").update(buf).digest("hex") });
      return;
    } catch (err) {
      if (attempt === RETRIES) await log({ ...v, status: "error", error: String(err) });
      else await new Promise((r) => setTimeout(r, 1000 * 2 ** attempt));
    }
  }
}

async function main(files) {
  const root = process.env.H2X_DATA ?? join(homedir(), "h2x-data");
  await mkdir(root, { recursive: true });
  const rows = (await Promise.all(files.map(async (f) => parseCsv(await readFile(f, "utf8"))))).flat();
  const todo = uniqueVersions(rows);
  const logPath = join(root, "fetch.jsonl");
  const log = (o) => appendFile(logPath, JSON.stringify(o) + "\n");
  let next = 0;
  let done = 0;
  const worker = async () => {
    while (next < todo.length) {
      const v = todo[next++];
      await fetchOne(v, root, log);
      if (++done % 200 === 0) console.error(`${done}/${todo.length}`);
    }
  };
  await Promise.all(Array.from({ length: CONCURRENCY }, worker));
  console.error(`done: ${todo.length} file versions`);
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? "").href) await main(process.argv.slice(2));
