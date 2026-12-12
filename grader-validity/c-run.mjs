// C1–C3 and C5 runs (C-PREREGISTRATION.md) with the analyzer's own modules, one at a time.
// Rows go to c-results.jsonl; a rerun skips keys already there.
//   node c-run.mjs c1-imports <e1-data>              print the import lines of each S1 pair (for labelling)
//   node c-run.mjs c1 <e1-data> <analyzer-dir>        local two-commit repositories from E1 variants
//   node c-run.mjs c3 <analyzer-dir>                  the C3 sample: sparse checkout + importCycles
//   node c-run.mjs c2 <analyzer-dir> <tools-dir>      C2: full head checkout, ours (--all) vs ESLint / grimp
import { execFileSync } from "node:child_process";
import { appendFileSync, existsSync, mkdirSync, mkdtempSync, readFileSync, realpathSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { partPath } from "./e1-transform.mjs";

/** C_ROUND=r2 (amendment 3) reads c3-sample-r2.csv and c3-paths-r2.jsonl and writes c-results-r2.jsonl. */
const ROUND = process.env.C_ROUND ? `-${process.env.C_ROUND}` : "";
const OUT = `c-results${ROUND}.jsonl`;
export const C2_PER_GROUP = 40;
export const C2_MAX_KB = 500 * 1024;

/** Rows of a small CSV without quoted commas in the columns we read. */
export function parseCsv(text) {
  const [head, ...lines] = text.trim().split("\n");
  const keys = head.split(",");
  return lines.map((line) => {
    const cells = line.match(/("([^"]|"")*"|[^,]*)(,|$)/g).map((c) => c.replace(/,$/, "").replace(/^"|"$/g, "").replaceAll('""', '"'));
    return Object.fromEntries(keys.map((k, i) => [k, cells[i] ?? ""]));
  });
}

const done = () => new Set(existsSync(OUT) ? readFileSync(OUT, "utf8").trim().split("\n").filter(Boolean).map((l) => JSON.parse(l).key) : []);
const record = (row) => appendFileSync(OUT, JSON.stringify(row) + "\n");
const git = (cwd, args) => execFileSync("git", args, { cwd, encoding: "utf8", maxBuffer: 256 * 1024 * 1024 }).trim();

/** A repository with `base` committed, then `head` replacing it; returns [dir, baseSha, headSha]. */
export function twoCommits(base, head) {
  const dir = mkdtempSync(join(tmpdir(), "c1-"));
  git(dir, ["init", "-q"]);
  const commit = (files) => {
    for (const f of git(dir, ["ls-files"]).split("\n").filter(Boolean)) rmSync(join(dir, f));
    for (const [rel, text] of Object.entries(files)) {
      mkdirSync(dirname(join(dir, rel)), { recursive: true });
      writeFileSync(join(dir, rel), text);
    }
    git(dir, ["add", "-A"]);
    git(dir, ["-c", "user.name=c", "-c", "user.email=c@example.com", "commit", "-q", "--allow-empty", "-m", "c"]);
    return git(dir, ["rev-parse", "HEAD"]);
  };
  return [dir, commit(base), commit(head)];
}

/** E1 versions of one file as {path: text} maps: original, and each ok variant. */
export function e1Versions(data, file, transforms) {
  const read = (...p) => readFileSync(join(data, ...p), "utf8");
  const original = { [file.path]: read("src", file.id, file.path) };
  const out = [["identity", original]];
  for (const t of transforms.filter((t) => t.id === file.id && t.status === "ok" && ["N1", "N2", "S1"].includes(t.transform))) {
    const files = { [file.path]: read("variants", file.id, t.transform, "main", file.path) };
    if (t.transform === "S1") files[partPath(file.path)] = read("variants", file.id, "S1", "part", partPath(file.path));
    out.push([t.transform, files]);
  }
  return { original, versions: out };
}

const IMPORT_LINE = /^\s*(import\b|export\b.*\bfrom\b|from\s+\S+\s+import\b|.*\brequire\s*\()/;

function c1Imports(data) {
  const files = parseCsv(readFileSync("e1-files.csv", "utf8"));
  const transforms = parseCsv(readFileSync("e1-transforms.csv", "utf8"));
  for (const f of files) {
    const s1 = e1Versions(data, f, transforms).versions.find(([v]) => v === "S1");
    if (!s1) continue;
    console.log(`\n=== ${f.id} ${f.language}`);
    for (const [path, text] of Object.entries(s1[1])) {
      console.log(`--- ${path}`);
      text.split("\n").forEach((line, i) => IMPORT_LINE.test(line) && console.log(`${i + 1}: ${line}`));
    }
  }
}

async function c1(data, analyzer) {
  const { importCycles } = await import(join(analyzer, "src/cycles.mjs"));
  const files = parseCsv(readFileSync("e1-files.csv", "utf8"));
  const transforms = parseCsv(readFileSync("e1-transforms.csv", "utf8"));
  const seen = done();
  for (const f of files) {
    const { original, versions } = e1Versions(data, f, transforms);
    for (const [variant, head] of versions) {
      const key = `C1:${f.id}:${variant}`;
      if (seen.has(key)) continue;
      const [dir, baseSha, headRev] = twoCommits(original, head);
      try {
        const r = await importCycles(dir, { headRev, baseSha, paths: Object.keys(head) });
        record({ key, study: "C1", id: f.id, variant, language: f.language, ...r });
      } catch (err) {
        record({ key, study: "C1", id: f.id, variant, language: f.language, error: String(err.message).slice(0, 300) });
      } finally {
        rmSync(dir, { recursive: true, force: true });
      }
    }
  }
}

function sampleRows() {
  const paths = new Map(readFileSync(`c3-paths${ROUND}.jsonl`, "utf8").trim().split("\n").map((l) => JSON.parse(l)).map((r) => [`${r.repo}#${r.pr}`, r.paths]));
  return parseCsv(readFileSync(`c3-sample${ROUND}.csv`, "utf8")).map((r) => ({ ...r, paths: paths.get(`${r.repo}#${r.pr}`) ?? [] }));
}

async function c3(analyzer) {
  const { checkout } = await import(join(analyzer, "src/checkout.mjs"));
  const { importCycles } = await import(join(analyzer, "src/cycles.mjs"));
  const seen = done();
  for (const s of sampleRows()) {
    const key = `C3:${s.repo}#${s.pr}`;
    if (seen.has(key)) continue;
    const row = { key, study: "C3", group: s.group, repo: s.repo, pr: Number(s.pr), head: s.head, base: s.base };
    const started = performance.now();
    let dir = null;
    try {
      dir = await checkout({ repoUrl: `https://github.com/${s.repo}`, sha: s.head, paths: s.paths });
      const checkoutMs = Math.round(performance.now() - started);
      record({ ...row, checkoutMs, ...(await importCycles(dir, { baseSha: s.base, paths: s.paths })) });
    } catch (err) {
      record({ ...row, error: String(err.message).slice(0, 300) });
    } finally {
      if (dir) rmSync(dir, { recursive: true, force: true });
    }
    console.log(key);
  }
}

/** The C2 subset: the first C2_PER_GROUP PRs per group, in sample order, of repositories ≤ 500 MB. */
export function c2Subset(rows) {
  const taken = new Map();
  return rows.filter((r) => {
    const n = taken.get(r.group) ?? 0;
    if (n >= C2_PER_GROUP || Number(r.size_kb) > C2_MAX_KB) return false;
    taken.set(r.group, n + 1);
    return true;
  });
}

async function c2(analyzer, tools) {
  const { importCycles } = await import(join(analyzer, "src/cycles.mjs"));
  const { isGraphFile } = await import(join(analyzer, "src/import-resolve.mjs"));
  const { isSource } = await import(join(analyzer, "src/paths.mjs"));
  const { theirsJs } = await import(join(process.cwd(), "c2-eslint.mjs"));
  const seen = done();
  for (const s of c2Subset(sampleRows())) {
    const key = `C2:${s.repo}#${s.pr}`;
    if (seen.has(key)) continue;
    const dir = realpathSync(mkdtempSync(join(tmpdir(), "c2-"))); // real path: macOS tmpdir is under the /var symlink (amendment 1)
    const row = { key, study: "C2", group: s.group, repo: s.repo, pr: Number(s.pr) };
    try {
      git(dir, ["init", "-q"]);
      git(dir, ["remote", "add", "origin", `https://github.com/${s.repo}`]);
      git(dir, ["fetch", "-q", "--depth=1", "origin", s.head]);
      git(dir, ["checkout", "-q", "FETCH_HEAD"]);
      const starts = [...new Set(s.paths)].filter((p) => existsSync(join(dir, p)) && isGraphFile(p) && isSource(p));
      const ours = await importCycles(dir, { baseSha: "", paths: starts, includeOld: true, maxCycles: 100000 });
      const inCycle = new Set(ours.cycles.flatMap((c) => c.files));
      const js = starts.filter((p) => !p.endsWith(".py"));
      const py = starts.filter((p) => p.endsWith(".py"));
      const theirs = { ...(js.length ? await theirsJs(tools, dir, js) : {}), ...(py.length ? theirsPy(tools, dir, py) : {}) };
      const files = starts.map((file) => ({ file, ours: inCycle.has(file), theirs: theirs[file] ?? { error: "no answer" } }));
      record({ ...row, incomplete: ours.incomplete, files });
    } catch (err) {
      record({ ...row, error: String(err.message).slice(0, 300) });
    } finally {
      rmSync(dir, { recursive: true, force: true });
    }
    console.log(key);
  }
}

/** grimp through the tools venv: {file: {cycle: boolean} | {error}}. */
function theirsPy(tools, dir, files) {
  const python = join(tools, "venv/bin/python");
  return JSON.parse(execFileSync(python, ["-I", join(process.cwd(), "c2_grimp.py"), dir, ...files], { encoding: "utf8", maxBuffer: 64 * 1024 * 1024 }));
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const [task, a, b] = process.argv.slice(2);
  if (task === "c1-imports" && a) c1Imports(a);
  else if (task === "c1" && a && b) await c1(a, b);
  else if (task === "c3" && a) await c3(a);
  else if (task === "c2" && a && b) await c2(a, b);
  else throw new Error("usage: see the header of c-run.mjs");
}
