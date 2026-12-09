// V5: rule-based measures for every M2 file (see PREREGISTRATION.md), joined to the criterion
// scores and line counts. JS/TS measures come from the TypeScript parser here, Python ones from
// measures_py.py, within-file duplication from jscpd over the whole set.
//   node measures.mjs   → measures.csv
import { execFileSync } from "node:child_process";
import { readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import ts from "typescript";
import { countPatterns } from "../validity-study/patterns.mjs";
import { formatCsv, parseCsv } from "../validity-study/csv.mjs";
import { fileName, m2Rows } from "./fetch.mjs";

const DIR = "work/m2";
const SHORT_OK = new Set(["i", "j", "k", "_", "e", "x", "y"]);
const kindOf = (p) => (/\.tsx$/.test(p) ? ts.ScriptKind.TSX : /\.ts$/.test(p) ? ts.ScriptKind.TS : /\.jsx$/.test(p) ? ts.ScriptKind.JSX : ts.ScriptKind.JS);

/** Maximum indentation depth of code lines, in units of the file's smallest indent. */
export function indentDepth(src, commentLine) {
  const widths = src
    .split("\n")
    .filter((l) => l.trim() && !commentLine(l.trim()))
    .map((l) => l.replace(/\t/g, "    ").match(/^ */)[0].length);
  const unit = Math.min(...widths.filter((w) => w > 0));
  return Number.isFinite(unit) ? Math.floor(Math.max(...widths) / unit) : 0;
}

function walk(node, visit) {
  visit(node);
  ts.forEachChild(node, (c) => walk(c, visit));
}

export function jsMeasures(path, src) {
  const sf = ts.createSourceFile(path, src, ts.ScriptTarget.Latest, true, kindOf(path));
  const names = [];
  const commentLines = new Set();
  let anyCount = 0;
  const lineOf = (pos) => sf.getLineAndCharacterOfPosition(pos).line;
  const addComments = (ranges) => ranges?.forEach((r) => { for (let l = lineOf(r.pos); l <= lineOf(r.end); l++) commentLines.add(l); });
  walk(sf, (n) => {
    if ((ts.isVariableDeclaration(n) || ts.isParameter(n) || ts.isFunctionDeclaration(n) || ts.isClassDeclaration(n) || ts.isBindingElement(n)) && n.name && ts.isIdentifier(n.name)) names.push(n.name.text);
    if (n.kind === ts.SyntaxKind.AnyKeyword) anyCount++;
    addComments(ts.getLeadingCommentRanges(src, n.getFullStart()));
    addComments(ts.getTrailingCommentRanges(src, n.end));
  });
  const declared = [...new Set(names)];
  const lines = src.split("\n");
  const nonblank = lines.filter((l) => l.trim()).length;
  const blankComment = [...commentLines].filter((l) => lines[l]?.trim()).length;
  return {
    indent: indentDepth(src, (t) => /^(\/\/|\/\*|\*)/.test(t)),
    shortNames: declared.length ? declared.filter((x) => x.length <= 2 && !SHORT_OK.has(x)).length / declared.length : "",
    comments: nonblank ? blankComment / nonblank : "",
    tsAnyPer100: /\.tsx?$/.test(path) ? (anyCount * 100) / Math.max(1, lines.length) : "",
  };
}

/** Error-handling measure (H4 rules): dummy or log-only handlers over handlers. */
export function swallowShare(path, src) {
  const c = countPatterns(path, src);
  return c.handlers ? (c.dummy + c.logOnly) / c.handlers : "";
}

/** Share of each file's lines inside a clone whose two sides are both in that file. jscpd skips
 *  files under --min-tokens (they cannot hold a 50-token clone: 0) and formats it does not
 *  know (.mjs, .cjs: no measure). */
export function duplicationShares(duplicates, linesOf) {
  const covered = new Map();
  for (const d of duplicates) {
    if (d.firstFile.name !== d.secondFile.name) continue;
    const set = covered.get(d.firstFile.name) ?? new Set();
    for (const f of [d.firstFile, d.secondFile]) for (let l = f.startLoc.line; l <= f.endLoc.line; l++) set.add(l);
    covered.set(d.firstFile.name, set);
  }
  return (name) => (/\.[cm]js$/.test(name) ? "" : covered.has(name) ? covered.get(name).size / linesOf(name) : 0);
}

function jscpdReport() {
  rmSync("/tmp/gv-jscpd", { recursive: true, force: true });
  execFileSync("npx", ["jscpd", "-k", "50", "-l", "5", "-r", "json,silent", "-o", "/tmp/gv-jscpd", DIR], { stdio: "ignore" });
  return JSON.parse(readFileSync("/tmp/gv-jscpd/jscpd-report.json", "utf8"));
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const study = (f) => parseCsv(readFileSync(new URL(`../validity-study/${f}`, import.meta.url), "utf8"));
  const rows = m2Rows(study("commits.csv"), study("blobs.csv"));
  const criteria = new Map(study("criteria.csv").map((c) => [`${c.repo}/${c.path}`, c]));
  const outcomes = new Map(study("outcomes.csv").map((o) => [`${o.repo}/${o.path}`, o]));
  const py = new Map(
    execFileSync("python3", ["-I", "measures_py.py"], { input: readdirSync(DIR).filter((f) => f.endsWith(".py")).map((f) => `${DIR}/${f}`).join("\n"), encoding: "utf8", maxBuffer: 1 << 26 })
      .trim().split("\n").map((l) => JSON.parse(l)).map((m) => [m.file, m]),
  );
  const report = jscpdReport();
  const out = rows.map((r) => {
    const file = fileName(r);
    const src = readFileSync(`${DIR}/${file}`, "utf8");
    const lines = src.split("\n").length;
    const python = file.endsWith(".py");
    const m = python ? py.get(file) ?? {} : jsMeasures(file, src);
    const c = criteria.get(`${r.repo}/${r.path}`) ?? {};
    return {
      repo: r.repo, path: r.path, language: python ? "python" : "javascript", lines: outcomes.get(`${r.repo}/${r.path}`)?.lines ?? lines,
      analysability: c.analysability, naming: c.naming, comments: c.comments, error_handling: c.error_handling, dead_code: c.dead_code, types: c.types,
      cohesion: c.cohesion, testability: c.testability,
      m_indent: m.error ? "" : m.indent, m_shortNames: m.shortNames ?? "", m_comments: m.comments ?? "",
      m_swallow: swallowShare(file, src), m_dup: "", m_tsAny: m.tsAnyPer100 ?? "", m_pyAnnotated: m.pyAnnotated ?? "", file,
    };
  });
  const shares = duplicationShares(report.duplicates, (name) => readFileSync(`${DIR}/${name}`, "utf8").split("\n").length);
  for (const o of out) o.m_dup = shares(o.file);
  writeFileSync("measures.csv", formatCsv(out.map(({ file, ...rest }) => rest)));
  console.log(`${out.length} files; jscpd analysed ${report.statistics.total.sources}`);
}
