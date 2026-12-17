// S3 stage B, the flagged items (PREREGISTRATION-S3.md, "Reading of flagged items").
//
//   node s3-items.mjs list   s3-items.csv: every finding on a test-repository PR, and which are drawn
//   node s3-items.mjs fill   the drawn items' prompts (s3-item-prompt.md) into ~/s3-data/prompts
//
// Prompts hold code of public repositories: they stay in ~/s3-data.
import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { beforeTexts, checkout, DATA, diffOf, fetchCommits, git, openRepo } from "./s3-run.mjs";

const { JS, jsFacts, NOT_TEXT } = await import("./s3-checks.mjs");
const HERE = import.meta.dirname;
const { isSource } = await import(join(HERE, "../../analyzer-deploy/src/paths.mjs"));
const SEED = 20261217;
const HUNK_LINES = 150, DEFINITION_LINES = 80, LIST_FILES = 5;
const PROMPTS = join(DATA, "prompts");
const readJsonl = (f) => readFileSync(f, "utf8").split("\n").filter(Boolean).map((l) => JSON.parse(l));

/** Every finding on the test PRs, in the order of the sample, with its id. */
function items() {
  const order = readFileSync(join(HERE, "s3-sample.csv"), "utf8").trim().split("\n").slice(1).map((l) => l.split(","));
  const found = new Map(readJsonl(join(DATA, "findings.jsonl")).map((f) => [`${f.repo}#${f.pr}`, f]));
  return order.map((o) => found.get(`${o[0]}#${o[2]}`)).filter((f) => f?.role === "test").flatMap((f) => f.found.map((x) => ({ ...x, repo: f.repo, pr: f.pr, head: f.head, base: f.base }))).map((x, i) => ({ item: `I${String(i + 1).padStart(4, "0")}`, ...x }));
}

/** The seeded draw: 15 of U1 and 15 of U2 (one rule's shortfall filled from the other) and 30 of M. */
const DRAW = `
import json, random, sys
ids = json.load(sys.stdin)
rnd = random.Random(${SEED})
order = {}
for rule in ("U1", "U2", "M"):
    order[rule] = sorted(ids[rule])
    rnd.shuffle(order[rule])
u1, u2 = order["U1"], order["U2"]
n1 = min(len(u1), max(15, 30 - len(u2)))
n2 = min(len(u2), 30 - n1)
print(json.dumps(u1[:n1] + u2[:n2] + order["M"][:30]))
`;

function list() {
  const all = items();
  const ids = Object.fromEntries(["U1", "U2", "M"].map((r) => [r, all.filter((x) => x.rule === r).map((x) => x.item)]));
  const drawn = new Set(JSON.parse(execFileSync("python3", ["-I", "-c", DRAW], { input: JSON.stringify(ids), encoding: "utf8" })));
  const cell = (v) => (/[",\n]/.test(String(v)) ? `"${String(v).replaceAll('"', '""')}"` : String(v));
  writeFileSync(join(HERE, "s3-items.csv"), [["item", "repo", "pr", "rule", "path", "line", "drawn"], ...all.map((x) => [x.item, x.repo, x.pr, x.rule, x.path, x.line, Number(drawn.has(x.item))].map(cell))].map((r) => r.join(",")).join("\n") + "\n");
  writeFileSync(join(DATA, "drawn.json"), JSON.stringify(all.filter((x) => drawn.has(x.item))));
  console.log(`${all.length} items, ${drawn.size} drawn`, Object.fromEntries(Object.entries(ids).map(([r, v]) => [r, v.length])));
}

const cut = (text, most) => {
  const lines = text.split("\n");
  return lines.length <= most ? text : `${lines.slice(0, most).join("\n")}\n[${lines.length - most} more lines left out]`;
};

/** The definition of `name` in a file of the tree, null when it is not at the top level. */
function definition(tree, path, name) {
  const text = readFileSync(join(tree, path), "utf8");
  const facts = JS.test(path) ? jsFacts(path, text) : JSON.parse(execFileSync("python3", ["-I", join(HERE, "s3_pyfacts.py")], { input: JSON.stringify({ facts: { [path]: text }, compare: [] }), encoding: "utf8", maxBuffer: 1 << 28 })).facts[path];
  const d = facts?.decls.find((x) => x.name === name);
  return d ? `${path}:${d.start}\n${cut(text.split("\n").slice(d.start - 1, d.end).join("\n"), DEFINITION_LINES)}` : null;
}

function hunks(dir, x, changes, paths) {
  const size = (p) => changes.find((c) => c.path === p)?.lines ?? 0;
  const list = [...new Set(paths)].sort((a, b) => size(b) - size(a) || (a < b ? -1 : 1));
  const shown = list.slice(0, LIST_FILES).map((p) => { const c = changes.find((y) => y.path === p); return git(dir, "diff", "--no-ext-diff", "-M", x.base, x.head, "--", ...new Set([c.old ?? p, p])).trimEnd(); });
  const text = cut(shown.join("\n\n"), HUNK_LINES);
  return list.length > LIST_FILES ? `${text}\n[${list.length - LIST_FILES} more files left out]` : text;
}

/** The lines that use the old name in the files that were left, with three lines around each. */
function usesText(tree, x) {
  const word = new RegExp(`(?<![\\w$])${x.old.replace(/[$]/g, "\\$&")}(?![\\w$])`);
  const shown = x.remaining.slice(0, LIST_FILES).map(({ path }) => {
    const lines = readFileSync(join(tree, path), "utf8").split("\n");
    const keep = new Set(lines.flatMap((l, i) => (word.test(l) ? [-3, -2, -1, 0, 1, 2, 3].map((d) => i + d) : [])));
    let last = -1;
    const out = [];
    for (const i of [...keep].filter((i) => i >= 0 && i < lines.length).sort((a, b) => a - b)) { if (i !== last + 1) out.push("..."); out.push(`${i + 1}: ${lines[i]}`); last = i; }
    return `${path}\n${out.join("\n")}`;
  });
  const text = cut(shown.join("\n\n"), HUNK_LINES);
  return x.remaining.length > LIST_FILES ? `${text}\n[${x.remaining.length - LIST_FILES} more files left out]` : text;
}

/** How a file is reached: the files that import it, by its name in an import statement. */
function reachability(tree, tracked, path) {
  const stem = path.split("/").at(-1).replace(/\.\w+$/, "");
  const name = /^(index|__init__)$/.test(stem) ? path.split("/").at(-2) ?? stem : stem;
  const esc = name.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const re = JS.test(path) ? new RegExp(`(?:from|import|require\\()\\s*\\(?["'][^"']*(?:/|^)?${esc}(?:\\.\\w+)?["']`) : new RegExp(`^\\s*(?:from\\s+[.\\w]*\\b${esc}\\s+import|import\\s+[.\\w]*\\b${esc}\\b|from\\s+[.\\w]+\\s+import\\s+.*\\b${esc}\\b)`, "m");
  const readers = tracked.filter((p) => p !== path && (JS.test(p) || p.endsWith(".py")) && !NOT_TEXT.test(p) && existsSync(join(tree, p)) && re.test(readFileSync(join(tree, p), "utf8")));
  const entry = "The file is not a package entry point that the search knows, and no index file passes on all of its exports.";
  return readers.length ? `${entry} Files with an import that names this file: ${readers.slice(0, 10).join(", ")}${readers.length > 10 ? ` and ${readers.length - 10} more` : ""}.` : `${entry} No file with an import that names this file was found.`;
}

const title = (x) => execFileSync("gh", ["api", `repos/${x.repo}/pulls/${x.pr}`, "--jq", ".title"], { encoding: "utf8" }).trim();

function fields(dir, tree, tracked, changes, x) {
  if (x.rule === "U1") return { repo: x.repo, old_symbol: x.old, new_symbol: x.now, switched_hunks: hunks(dir, x, changes, x.switched.map((s) => s.path)), remaining_uses: usesText(tree, x), old_definition: definition(tree, x.home, x.old), new_definition: definition(tree, x.new_path, x.now) };
  if (x.rule === "U2") return { repo: x.repo, path: x.path, new_definition: definition(tree, x.path, x.name), reachability: reachability(tree, tracked, x.path), file_hunks: hunks(dir, x, changes, [x.path]) };
  return { repo: x.repo, title: title(x), behaviour_files_with_hunks: hunks(dir, x, changes, x.behaviour), cosmetic_files_with_hunks: hunks(dir, x, changes, x.cosmetic) };
}

function templates() {
  const text = readFileSync(join(HERE, "s3-item-prompt.md"), "utf8");
  return Object.fromEntries([...text.matchAll(/^## Rule (\w+)[^\n]*\n+```\n([\s\S]*?)\n```/gm)].map((m) => [m[1], m[2]]));
}

function fill() {
  mkdirSync(PROMPTS, { recursive: true });
  const prompts = templates();
  const dir = join(DATA, "work", "items");
  for (const [repo, xs] of Map.groupBy(JSON.parse(readFileSync(join(DATA, "drawn.json"), "utf8")), (x) => x.repo)) {
    openRepo(repo, dir);
    for (const x of xs) {
      fetchCommits(dir, x.base, x.head);
      const changes = diffOf(dir, x.base, x.head);
      const { tree, tracked } = checkout(dir, x.head, NOT_TEXT);
      beforeTexts(dir, x.base, changes.filter((c) => isSource(c.path)));
      const given = fields(dir, tree, tracked, changes, x);
      writeFileSync(join(PROMPTS, `${x.item}.txt`), prompts[x.rule].replace(/\{\{(\w+)\}\}/g, (_, k) => { if (given[k] === undefined) throw new Error(`no field ${k}`); return given[k] ?? "(no definition at the top level of the file was found)"; }));
      console.log(x.item, x.rule);
    }
    for (const d of [dir, `${dir}-tree`]) rmSync(d, { recursive: true, force: true });
  }
}

({ list, fill })[process.argv[2]]();
