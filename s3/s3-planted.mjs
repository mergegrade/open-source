// S3 stage B, the planted cases of rule U1 (PREREGISTRATION-S3.md, "Planted cases"). Run after the
// freeze. Functions and importers are found with plain text search only; nothing of s3-checks.mjs is
// used but the check under test.
//
//   node s3-planted.mjs <slop1-agent-candidates.csv> <folder with the slop samples>   → s3-planted.csv
//
// Walk: the repositories of the candidate list outside s3-sample.csv's and the slop samples, drawn as
// the sample was (names sorted, shuffled once a group with the seed, by s3_planted_order.py). In a
// repository: the functions exported in non-test sources, of a name that one file only defines, that at
// least 3 other non-test files import from that file, in an order drawn with the seed; up to 3 become
// cases, positive and negative in turn, until a group has 15 of each.
// S3_TRIAL=dev tries it on the dev repositories, before the freeze.
import { execFileSync } from "node:child_process";
import { appendFileSync, existsSync, readFileSync, rmSync, statfsSync, writeFileSync } from "node:fs";
import { join, posix } from "node:path";
import { checkout, DATA, git, openRepo } from "./s3-run.mjs";

const { NOT_TEXT, runChecks } = await import("./s3-checks.mjs");
const ANALYZER = join(import.meta.dirname, "../../analyzer-deploy");
const { isSource } = await import(join(ANALYZER, "src/paths.mjs"));
const { isTestFile } = await import(join(ANALYZER, "src/tests.mjs"));

const EACH = 15, PER_REPO = 3, IMPORTERS = 3, SEED = 20261217;
const TRIAL = process.env.S3_TRIAL === "dev"; // before the freeze: the dev repositories, nothing written to this folder
const LOCAL = join(DATA, TRIAL ? "planted-trial.jsonl" : "planted.jsonl");
const COLUMNS = ["case", "repo", "sha", "kind", "flagged", "status"];
const LANGUAGE = { js: /\.(ts|tsx|js|jsx|mjs|cjs)$/, py: /\.py$/ };
const DEFINED = { js: /^export (?:async )?function (\w{4,})/gm, py: /^(?:async )?def ([a-z]\w{3,})/gm };

const order = (args) => JSON.parse(execFileSync("python3", [join(import.meta.dirname, "s3_planted_order.py"), ...args], { encoding: "utf8", maxBuffer: 1 << 28 }));
const word = (n) => new RegExp(`(?<![\\w$])${n}(?![\\w$])`, "g");
const stem = (p) => posix.basename(p).replace(/\.\w+$/, "");

/** Whether `text` has an import statement that takes `name` from a module called like `home`. */
function takes(text, name, home, group) {
  const called = /^(index|__init__)$/.test(stem(home)) ? posix.basename(posix.dirname(home)) : stem(home);
  const re = group === "js" ? /import\s+(?:type\s+)?(?:\w+\s*,\s*)?\{([^}]*)\}\s*from\s*["']([^"']+)["']/g : /^[ \t]*from[ \t]+([.\w]+)[ \t]+import[ \t]+(\([^)]*\)|[^\n]*)/gm;
  return [...text.matchAll(re)].some((m) => {
    const [names, from] = group === "js" ? [m[1], posix.basename(m[2]).replace(/\.[cm]?[jt]sx?$/, "")] : [m[2], m[1].split(".").at(-1)];
    return from === called && word(name).test(names);
  });
}

/** The text of the function at `at`: to the first line that starts with "}" (js), or to the next line that is not indented (py). */
function functionText(text, at, group) {
  const lines = text.slice(at).split("\n");
  let end = 1;
  if (group === "js") { while (end < lines.length && !/^\}/.test(lines[end - 1])) end++; return lines.slice(0, end).join("\n"); }
  while (end < lines.length && !/^\):|^\) *->|^[^\s#)]/.test(lines[end])) end++;
  while (end < lines.length && /^\)/.test(lines[end])) { end++; while (end < lines.length && !/^\S/.test(lines[end])) end++; }
  return lines.slice(0, end).join("\n").trimEnd();
}

function options(tree, tracked, group) {
  const files = tracked.filter((p) => LANGUAGE[group].test(p) && isSource(p) && !isTestFile(p) && !NOT_TEXT.test(p));
  const texts = new Map(files.map((p) => [p, readFileSync(join(tree, p), "utf8")]).filter(([, t]) => t.length < 5e5));
  // Files by the words of their import statements, so that only files that could import a name are read.
  const statement = group === "js" ? /^import[\s\S]*?["'][^"']*["']/gm : /^[ \t]*from[ \t]+[.\w]+[ \t]+import[ \t]+(?:\([^)]*\)|[^\n]*)/gm;
  const named = new Map();
  for (const [p, t] of texts) for (const w of new Set((t.match(statement) ?? []).join(" ").match(/\w+/g))) named.has(w) ? named.get(w).push(p) : named.set(w, [p]);
  // An import is matched to a file by its name only, so a function name that two files define is left out.
  const homes = new Map();
  for (const text of texts.values()) for (const n of new Set([...text.matchAll(DEFINED[group])].map((m) => m[1]))) homes.set(n, (homes.get(n) ?? 0) + 1);
  const out = [];
  for (const [home, text] of texts) for (const m of text.matchAll(DEFINED[group])) {
    const name = m[1];
    if (homes.get(name) > 1) continue;
    const importers = (named.get(name) ?? []).filter((p) => p !== home && takes(texts.get(p), name, home, group));
    if (importers.length >= IMPORTERS) out.push({ home, name, at: m.index, importers });
  }
  return out;
}

function plant(tree, tracked, f, kind, group, left) {
  const next = group === "js" ? `${f.name}Next` : `${f.name}_next`;
  const home = readFileSync(join(tree, f.home), "utf8");
  const copy = functionText(home, f.at, group).replaceAll(word(f.name), next);
  const before = new Map([[f.home, home]]), after = new Map([[f.home, kind === "positive" ? `${home.trimEnd()}\n\n${group === "py" ? "\n" : ""}${copy}\n` : home.replaceAll(word(f.name), next)]]);
  // Tests that import the function are switched too, so that the old one has no reader but the one left behind.
  const readers = tracked.filter((p) => p !== f.home && LANGUAGE[group].test(p) && !NOT_TEXT.test(p)).filter((p) => { const t = existsSync(join(tree, p)) ? readFileSync(join(tree, p), "utf8") : ""; return t.includes(f.name) && takes(t, f.name, f.home, group); });
  for (const p of readers) {
    if (kind === "positive" && p === left) continue;
    const t = readFileSync(join(tree, p), "utf8");
    before.set(p, t);
    after.set(p, t.replaceAll(word(f.name), next));
  }
  for (const [p, t] of after) writeFileSync(join(tree, p), t);
  try {
    const found = runChecks({ dir: tree, tracked, changes: [...after.keys()].map((path) => ({ status: "M", path })), before, isSource, isTest: isTestFile });
    return found.filter((x) => x.rule === "U1");
  } finally {
    for (const [p, t] of before) writeFileSync(join(tree, p), t);
  }
}

async function main() {
  const [listing, slop] = process.argv.slice(2);
  if (!TRIAL) execFileSync("node", [join(import.meta.dirname, "s3-run.mjs"), "frozen"]); // throws before the freeze
  const walk = order(TRIAL ? ["dev"] : [listing, slop]);
  const rows = existsSync(LOCAL) ? readFileSync(LOCAL, "utf8").split("\n").filter(Boolean).map((l) => JSON.parse(l)) : [];
  const dir = join(DATA, "work", "planted");
  for (const group of ["js", "py"]) {
    const mine = () => rows.filter((r) => r.group === group && r.kind);
    for (const { repo, draws } of walk[group]) {
      const count = (k) => mine().filter((r) => r.kind === k).length;
      if (count("positive") >= EACH && count("negative") >= EACH) break;
      if (rows.some((r) => r.repo === repo)) continue;
      const d = statfsSync("/System/Volumes/Data");
      if (d.bavail * d.bsize < 4e9) throw new Error("free disk under 4 GB");
      const note = (r) => { rows.push(r); appendFileSync(LOCAL, JSON.stringify(r) + "\n"); };
      try {
        openRepo(repo, dir);
        git(dir, "fetch", "-q", "--no-tags", "--depth=1", "--filter=blob:none", "origin", "HEAD");
        const sha = git(dir, "rev-parse", "FETCH_HEAD").trim();
        const { tree, tracked } = checkout(dir, sha, NOT_TEXT);
        const found = options(tree, tracked, group).sort((a, b) => (a.home + a.name < b.home + b.name ? -1 : 1));
        const picked = found.map((f, i) => [draws[i % draws.length] + Math.floor(i / draws.length), f]).sort((a, b) => a[0] - b[0]).slice(0, PER_REPO).map(([, f]) => f);
        if (!picked.length) note({ group, repo, sha, kind: null });
        for (const [i, f] of picked.entries()) {
          const kind = count("positive") <= count("negative") ? "positive" : "negative";
          if (count(kind) >= EACH) break;
          const left = f.importers[Math.floor(draws[draws.length - 1 - i] * f.importers.length)];
          const row = { group, repo, sha, kind, name: f.name, home: f.home, left };
          try { const hits = plant(tree, tracked, f, kind, group, left); Object.assign(row, { flagged: Number(hits.some((h) => h.old === f.name)), any: hits.length, status: "ok" }); } catch (err) { Object.assign(row, { flagged: "", status: "error", error: String(err.message).slice(0, 300) }); }
          note(row);
          console.log(group, repo, kind, row.status, row.flagged);
        }
      } catch (err) {
        note({ group, repo, kind: null, error: String(err.stderr || err.message).slice(0, 300) });
      }
      for (const d2 of [dir, `${dir}-tree`]) rmSync(d2, { recursive: true, force: true });
    }
  }
  if (TRIAL) return;
  const cases = rows.filter((r) => r.kind).map((r, i) => ({ case: `P${String(i + 1).padStart(2, "0")}`, ...r }));
  writeFileSync(join(import.meta.dirname, "s3-planted.csv"), [COLUMNS, ...cases.map((c) => COLUMNS.map((k) => c[k]))].map((r) => r.join(",")).join("\n") + "\n");
  console.log("done", cases.length, "cases");
}

await main();
