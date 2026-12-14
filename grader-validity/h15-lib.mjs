// H15/H16 (H15-PREREGISTRATION.md, Amendment 1): the pure parts — which files are candidates, the
// seeded sample, bands and the selection of 60, the two prompts, the run order, what a run's
// exports and imports are, and the structural rule. No I/O here; h15-pick.mjs, h15-run.mjs and
// h15-structural.mjs do the I/O. Tested in h15.test.mjs.
import ts from "typescript";
import { random } from "../agent-pairs/x1.mjs";

export const SEED = 20261215;
export const SAMPLE_PER_REPO = 90;
export const MIN_LINES = 80;
export const MAX_LINES = 600;
export const PER_BAND = 20;
export const MIN_BAND = 15;
export const TOP = 85;
export const BANDS = ["low", "middle", "high"];
/** A named point counts as reached at 3.5 (the product's POINT_BELOW, src/feedback/prompt.ts). */
export const POINT_REACHED = 3.5;

/** The candidate extensions the preregistration names (TS, TSX, JS, JSX, MJS). The product's own
 *  path rule (isScoredPath) is applied as well, by the caller. */
export const CANDIDATE_EXT = /\.(ts|tsx|js|jsx|mjs)$/;
/** A source file for the extract-module rule: any JavaScript or TypeScript source, not a declaration. */
export const SOURCE_EXT = /\.(ts|tsx|js|jsx|mjs|cjs|mts|cts)$/;

/** Non-blank lines of a text. */
export const nonBlankLines = (text) => text.split(/\r?\n/).filter((l) => l.trim() !== "").length;

/** Whether a file is a candidate by path and size; functions are checked by the caller. */
export function candidateBySize(path, text, isScoredPath) {
  if (!CANDIDATE_EXT.test(path) || !isScoredPath(path)) return false;
  const n = nonBlankLines(text);
  return n >= MIN_LINES && n <= MAX_LINES;
}

/** Fisher-Yates with a seeded generator, so a sample can be re-created. */
export function shuffle(items, next) {
  const out = [...items];
  for (let i = out.length - 1; i > 0; i--) {
    const j = Math.floor(next() * (i + 1));
    [out[i], out[j]] = [out[j], out[i]];
  }
  return out;
}

/** At most 90 candidates per repository, seeded. Paths are sorted first so the draw does not depend
 *  on the order the file system lists them. Repositories are drawn in the order given, from one
 *  generator. Returns { repo: [paths in seeded order] }. */
export function sampleCandidates(byRepo, seed = SEED, n = SAMPLE_PER_REPO) {
  const next = random(seed);
  const out = {};
  for (const [repo, paths] of Object.entries(byRepo)) out[repo] = shuffle([...paths].sort(), next).slice(0, n);
  return out;
}

/** The preregistered band of a score, or null at 85 or more. */
export function band(score) {
  if (!(score < TOP)) return null;
  if (score < 50) return "low";
  if (score < 70) return "middle";
  return "high";
}

/** Tercile cut points (lower third, upper third) of scores under 85, by the nearest-rank rule. */
export function tercileCuts(scores) {
  const s = scores.filter((x) => x < TOP).sort((a, b) => a - b);
  if (!s.length) return null;
  const at = (q) => s[Math.min(s.length - 1, Math.max(0, Math.ceil(q * s.length) - 1))];
  return [at(1 / 3), at(2 / 3)];
}

const tercileBand = (score, [a, b]) => (!(score < TOP) ? null : score <= a ? "low" : score <= b ? "middle" : "high");

/** Bands for scored candidates ({ repo, path, score, order }), with the tercile fallback when any
 *  preregistered band has fewer than 15. Returns { rule: "fixed" | "terciles", cuts, rows } where each
 *  row gains `band`. */
export function assignBands(rows) {
  const fixed = rows.map((r) => ({ ...r, band: band(r.score) }));
  const counts = Object.fromEntries(BANDS.map((b) => [b, fixed.filter((r) => r.band === b).length]));
  if (BANDS.every((b) => counts[b] >= MIN_BAND)) return { rule: "fixed", cuts: [50, 70], counts, rows: fixed };
  const cuts = tercileCuts(rows.map((r) => r.score));
  const t = rows.map((r) => ({ ...r, band: cuts ? tercileBand(r.score, cuts) : null }));
  return { rule: "terciles", cuts, counts, rows: t };
}

/** 20 files per band, one repository at a time (repositories in `repoOrder`), each repository's
 *  files in their seeded sample order (`order`). A repository that runs out is skipped. */
export function selectFiles(rows, repoOrder, perBand = PER_BAND) {
  const picked = [];
  for (const b of BANDS) {
    const queues = repoOrder.map((repo) => rows.filter((r) => r.band === b && r.repo === repo).sort((x, y) => x.order - y.order));
    const taken = [];
    while (taken.length < perBand && queues.some((q) => q.length)) {
      for (const q of queues) if (q.length && taken.length < perBand) taken.push(q.shift());
    }
    picked.push(...taken);
  }
  return picked.map((r, i) => ({ ...r, file_id: `h15-${String(i + 1).padStart(2, "0")}` }));
}

/** Every file under both prompts, in a seeded order. */
export function schedule(files, seed = SEED) {
  const runs = files.flatMap((f) => ["G", "P"].map((prompt) => ({ file_id: f.file_id, prompt })));
  return shuffle(runs, random(seed)).map((r, i) => ({ ...r, order: i + 1 }));
}

/** The footer both prompts end with. */
export const footer = (finish) =>
  `Keep every exported name and signature of this file. Change other files only as far as this file's change needs it.\n${finish}`;

/** Prompt G: the generic instruction, the path, the footer. */
export const promptG = (path, finish) => `Improve the code quality of the file below without changing its behaviour.\n\n${path}\n\n${footer(finish)}`;

/** Prompt P: the product's fixPrompt text, unchanged, then the footer. */
export const promptP = (fixText, finish) => `${fixText}\n\n${footer(finish)}`;

/** The criteria a fix prompt names, from its point lines ("- Readability (3.1/5). Now: ..."),
 *  mapped back to criterion ids with the product's display names. */
export function namedCriteria(fixText, names) {
  const byName = new Map(Object.entries(names).map(([id, name]) => [name, id]));
  const out = [];
  for (const m of fixText.matchAll(/^- (.+?) \(\d\.\d\/5\)\. Now:/gm)) if (byName.has(m[1])) out.push(byName.get(m[1]));
  return out;
}

/** How many named criteria reach 3.5 in the after-score; null without an after-score. */
export function pointsReached(named, after) {
  if (!after) return null;
  return named.filter((c) => (after[c] ?? 0) >= POINT_REACHED).length;
}

const kindOf = (path) => (/\.tsx$/.test(path) ? ts.ScriptKind.TSX : /\.jsx$/.test(path) ? ts.ScriptKind.JSX : /\.(js|mjs|cjs)$/.test(path) ? ts.ScriptKind.JS : ts.ScriptKind.TS);
const parse = (path, text) => ts.createSourceFile(path, text, ts.ScriptTarget.Latest, true, kindOf(path));
const hasExport = (node) => (ts.getCombinedModifierFlags(node) & ts.ModifierFlags.Export) !== 0;
const isDefault = (node) => (ts.getCombinedModifierFlags(node) & ts.ModifierFlags.Default) !== 0;

function bindingNames(name) {
  if (ts.isIdentifier(name)) return [name.text];
  return name.elements.flatMap((e) => (ts.isOmittedExpression(e) ? [] : bindingNames(e.name)));
}

/** A file's exported names: declarations with `export`, `export default` (as "default"), export
 *  lists (`export { a as b }` gives "b"), `export * as ns` (ns) and `export * from "m"` ("* from m").
 *  Sorted, without repeats. */
export function exportedNames(path, text) {
  const out = new Set();
  for (const s of parse(path, text).statements) {
    if (ts.isExportAssignment(s)) out.add(s.isExportEquals ? "export=" : "default");
    else if (ts.isExportDeclaration(s)) {
      if (!s.exportClause) out.add(`* from ${s.moduleSpecifier?.text}`);
      else if (ts.isNamespaceExport(s.exportClause)) out.add(s.exportClause.name.text);
      else for (const e of s.exportClause.elements) out.add(e.name.text);
    } else if (hasExport(s)) {
      if (isDefault(s)) out.add("default");
      else if (ts.isVariableStatement(s)) for (const d of s.declarationList.declarations) bindingNames(d.name).forEach((n) => out.add(n));
      else if (s.name) out.add(s.name.text);
    }
  }
  return [...out].sort();
}

/** Module specifiers a file imports or re-exports: static imports, export-from, import(), require(). */
export function importSpecifiers(path, text) {
  const out = new Set();
  const visit = (node) => {
    if ((ts.isImportDeclaration(node) || ts.isExportDeclaration(node)) && node.moduleSpecifier && ts.isStringLiteral(node.moduleSpecifier)) out.add(node.moduleSpecifier.text);
    else if (ts.isCallExpression(node) && node.arguments.length && ts.isStringLiteralLike(node.arguments[0])) {
      if (node.expression.kind === ts.SyntaxKind.ImportKeyword || (ts.isIdentifier(node.expression) && node.expression.text === "require")) out.add(node.arguments[0].text);
    }
    ts.forEachChild(node, visit);
  };
  visit(parse(path, text));
  return [...out];
}

const dirOf = (p) => (p.includes("/") ? p.slice(0, p.lastIndexOf("/")) : "");
function join(dir, rel) {
  const parts = dir ? dir.split("/") : [];
  for (const seg of rel.split("/")) {
    if (seg === "" || seg === ".") continue;
    if (seg === "..") parts.pop();
    else parts.push(seg);
  }
  return parts.join("/");
}
const EXTS = [".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".mts", ".cts"];

/** Repository paths a relative specifier can name from `fromPath`: as written, with a source
 *  extension added, with a .js/.jsx/.mjs/.cjs extension swapped for its TypeScript form, or as a
 *  directory's index. Non-relative specifiers (packages, aliases) give none. */
export function resolveCandidates(fromPath, spec) {
  if (!spec.startsWith("./") && !spec.startsWith("../") && spec !== "." && spec !== "..") return [];
  const base = join(dirOf(fromPath), spec);
  const out = [base, ...EXTS.map((e) => base + e), ...EXTS.map((e) => `${base}/index${e}`)];
  const swap = { ".js": [".ts", ".tsx"], ".jsx": [".tsx"], ".mjs": [".mts"], ".cjs": [".cts"] };
  for (const [from, tos] of Object.entries(swap)) if (base.endsWith(from)) out.push(...tos.map((t) => base.slice(0, -from.length) + t));
  return out;
}

/** Created source files (repository paths) that the target, after the run, imports. */
export function importedCreated(targetPath, targetAfter, created) {
  const createdSet = new Set(created.filter((p) => SOURCE_EXT.test(p) && !p.endsWith(".d.ts")));
  if (!createdSet.size || targetAfter == null) return [];
  const hits = new Set();
  for (const spec of importSpecifiers(targetPath, targetAfter)) for (const c of resolveCandidates(targetPath, spec)) if (createdSet.has(c)) hits.add(c);
  return [...hits].sort();
}

/** The structural rule (preregistration, "structural"). `before` and `after` are the target's
 *  measures ({ functions, longest, ccMax, depthMax }; after is null when the target is gone),
 *  `createdFunctions` the functions in the source files the run created, `imported` the created
 *  files the target imports. */
export function structural({ before, after, createdFunctions = 0, imported = [] }) {
  const extractFunction = !!after && after.functions + createdFunctions > before.functions && after.longest <= before.longest - 5;
  const extractModule = imported.length > 0;
  const flatten = !!after && (before.ccMax - after.ccMax >= 3 || before.depthMax - after.depthMax >= 1);
  return { extractFunction, extractModule, flatten, any: extractFunction || extractModule || flatten };
}

/** Lines changed in the target and elsewhere, and files touched, from `git diff --numstat`. */
export function diffCounts(numstat, targetPath) {
  let target = 0;
  let outside = 0;
  let files = 0;
  for (const line of numstat.split("\n")) {
    if (!line.trim()) continue;
    const [a, d, ...rest] = line.split("\t");
    const n = a === "-" ? 0 : Number(a) + Number(d);
    files++;
    if (rest.join("\t") === targetPath) target += n;
    else outside += n;
  }
  return { lines_target: target, lines_outside: outside, files_touched: files };
}

/** Paths a run added, from `git diff --name-status`. */
export const addedPaths = (nameStatus) =>
  nameStatus.split("\n").filter((l) => l.startsWith("A\t")).map((l) => l.slice(2));

/** Whether a finished agent run was a harness error rather than an agent result: not a timeout,
 *  and the process failed or its stream has no successful result line. */
export function harnessError({ timedOut, exitCode, stream }) {
  if (timedOut) return false;
  const result = stream.split("\n").filter((l) => l.trim().startsWith("{")).map((l) => { try { return JSON.parse(l); } catch { return null; } }).findLast((e) => e?.type === "result");
  return exitCode !== 0 || !result || result.is_error === true;
}

const q = (v) => {
  const s = v == null ? "" : String(v);
  return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
};
/** CSV text with a header from `columns`. */
export const toCsv = (rows, columns) => [columns.join(","), ...rows.map((r) => columns.map((c) => q(r[c])).join(","))].join("\n") + "\n";

export const FILE_COLUMNS = ["file_id", "repo", "path", "lines", "score", "band", "order"];
export const RUN_COLUMNS = [
  "file_id", "repo", "path", "band", "prompt", "status", "changed", "tests_ok", "types_ok", "exports_same", "valid",
  "score_before", "score_after", "structural", "s_extract_function", "s_extract_module", "s_flatten",
  "lines_target", "lines_outside", "files_touched", "output_tokens", "turns", "seconds",
  "analysability_before", "analysability_after", "cohesion_before", "cohesion_after", "points_named", "points_reached",
];
