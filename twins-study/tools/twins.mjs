#!/usr/bin/env node
// Finds code added in the working tree that re-implements a function the repository already has.
// usage: node twins.mjs [repoRoot] [--base <git ref>] [--src <regex>]
//   --base  what "new" is measured against (default HEAD: uncommitted work; use main to check a whole branch)
//   --src   which files count as source (default: .ts/.tsx/.js/.mjs outside node_modules, dist, build and tests)
// Prints one line per suspected twin: where the new code is, which existing function it resembles, and how closely.
import { execSync } from "node:child_process";
import { readFileSync, existsSync } from "node:fs";
import { createRequire } from "node:module";
import { join, resolve } from "node:path";

const args = process.argv.slice(2);
const opt = (name, dflt) => { const i = args.indexOf(name); if (i < 0) return dflt; const v = args[i + 1]; args.splice(i, 2); return v; };
const BASE = opt("--base", "HEAD");
const SRC_RE = opt("--src", null);
const root = resolve(args[0] ?? process.cwd());
let ts;
try { ts = createRequire(join(root, "package.json"))("typescript"); }
catch { console.log("twins: skipped, this repository has no typescript package installed"); process.exit(0); }
const sh = (c) => execSync(c, { cwd: root, encoding: "utf8", maxBuffer: 1 << 26 });
const SRC = SRC_RE ? new RegExp(SRC_RE) : /^(?!.*(?:^|\/)(?:node_modules|dist|build|coverage|test|tests|__tests__)\/)(?!.*\.(?:test|spec|d)\.[cm]?[jt]sx?$).*\.(?:[cm]?[jt]sx?)$/;
const GLOBALS = new Set(["Math", "Number", "JSON", "Object", "Array", "String", "Promise", "Date", "Map", "Set", "fetch", "URL"]);
const MIN_TOKENS = 10;
const MIN_WHOLE_TOKENS = 25; // a whole-function match needs at least this many tokens on both sides      // shorter bodies are too generic to call twins
const WHOLE = 0.6;          // trigram Jaccard for a whole new function against an existing one
const INLINE = 0.85;        // share of an existing small function's trigrams found inside one window of new code

const addedLines = new Map(); // file -> Set(line)
// why: untracked files are read directly, so the tool never touches the git index.
for (const f of sh("git ls-files --others --exclude-standard").trim().split("\n").filter((x) => x && SRC.test(x))) {
  const n = readFileSync(join(root, f), "utf8").split("\n").length;
  addedLines.set(f, new Set(Array.from({ length: n }, (_, i) => i + 1)));
}
for (const f of sh(`git diff --name-only ${BASE}`).trim().split("\n").filter((x) => x && SRC.test(x) && existsSync(join(root, x)))) {
  const set = new Set();
  let line = 0;
  for (const l of sh(`git diff ${BASE} -U0 -- '${f}'`).split("\n")) {
    const h = /^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@/.exec(l);
    if (h) { line = +h[1]; continue; }
    if (l.startsWith("+") && !l.startsWith("+++")) set.add(line++);
  }
  addedLines.set(f, set);
}
if (!addedLines.size) { console.log("twins: no changed source files"); process.exit(0); }

function tokens(text) {
  const sc = ts.createScanner(ts.ScriptTarget.Latest, true, ts.LanguageVariant.Standard, text);
  const out = [];
  for (let k = sc.scan(); k !== ts.SyntaxKind.EndOfFileToken; k = sc.scan()) {
    // why: local names vary between twins, but members and globals they call (.reduce, .length, Math.round) do not.
    if (k === ts.SyntaxKind.Identifier) out.push(out.at(-1) === "." || GLOBALS.has(sc.getTokenText()) ? sc.getTokenText() : "I");
    else if (k === ts.SyntaxKind.StringLiteral || k === ts.SyntaxKind.NoSubstitutionTemplateLiteral || k === ts.SyntaxKind.TemplateHead) out.push("S");
    else if (k === ts.SyntaxKind.NumericLiteral) out.push(sc.getTokenText() === "0" || sc.getTokenText() === "1" || sc.getTokenText() === "2" ? sc.getTokenText() : "N");
    else out.push(sc.getTokenText());
  }
  return out;
}
const grams = (t) => { const s = new Set(); for (let i = 0; i + 2 < t.length; i++) s.add(t[i] + " " + t[i + 1] + " " + t[i + 2]); return s; };
const jaccard = (a, b) => { let n = 0; for (const g of a) if (b.has(g)) n++; return n / (a.size + b.size - n || 1); };
const containment = (small, big) => { let n = 0; for (const g of small) if (big.has(g)) n++; return n / (small.size || 1); };

function functions(file) {
  const text = readFileSync(join(root, file), "utf8");
  const sf = ts.createSourceFile(file, text, ts.ScriptTarget.Latest, true);
  const out = [];
  const nameOf = (n) => n.name?.getText?.() ?? (ts.isVariableDeclaration(n.parent) ? n.parent.name.getText() : ts.isPropertyAssignment(n.parent) ? n.parent.name.getText() : "<anonymous>");
  const visit = (n) => {
    if ((ts.isFunctionDeclaration(n) || ts.isArrowFunction(n) || ts.isFunctionExpression(n) || ts.isMethodDeclaration(n)) && n.body) {
      const body = n.body.getText(sf);
      const t = tokens(body);
      const start = sf.getLineAndCharacterOfPosition(n.getStart(sf)).line + 1;
      const end = sf.getLineAndCharacterOfPosition(n.getEnd()).line + 1;
      if (t.length >= MIN_TOKENS) out.push({ file, name: nameOf(n), start, end, toks: t, g: grams(t), exported: /\bexport\b/.test(n.getText(sf).slice(0, 40)) || /\bexport\b/.test(n.parent?.parent?.getText?.(sf).slice(0, 40) ?? "") });
    }
    ts.forEachChild(n, visit);
  };
  visit(sf);
  return out;
}

const all = sh("git ls-files -co --exclude-standard").split("\n").filter((f) => SRC.test(f) && !/\/dist\//.test(f) && existsSync(join(root, f)));
const fresh = [], old = [];
for (const f of all) for (const fn of functions(f)) {
  const added = addedLines.get(f);
  let n = 0;
  if (added) for (let l = fn.start; l <= fn.end; l++) if (added.has(l)) n++;
  (n / (fn.end - fn.start + 1) >= 0.5 ? fresh : old).push(fn);
}
const innermost = fresh.filter((a) => !fresh.some((b) => b !== a && b.file === a.file && b.start >= a.start && b.end <= a.end && (b.start > a.start || b.end < a.end) && b.toks.length >= MIN_TOKENS * 2));

const findings = [];
for (const n of fresh) {
  for (const o of old) {
    // why: a branch added inside an existing function is not a copy of that function.
    if (o.file === n.file && o.start <= n.end && n.start <= o.end) continue;
    const whole = jaccard(n.g, o.g);
    let inline = 0;
    if (o.name !== "<anonymous>" && o.g.size >= 14 && o.toks.length <= 80 && n.toks.length > o.toks.length) inline = containment(o.g, n.g);
    const sim = Math.max(whole, inline >= INLINE ? inline : 0);
    // why: one-line wrappers (an SDK method per endpoint) share their shape by design; only judge bodies with substance.
    if ((whole >= WHOLE && Math.min(n.g.size, o.g.size) >= 14 && Math.min(n.toks.length, o.toks.length) >= MIN_WHOLE_TOKENS) || inline >= INLINE) findings.push({ n, o, sim, kind: whole >= WHOLE ? "whole" : "inline" });
  }
}
// why: a new function that looks like three or more neighbours in its own file follows that file's pattern
// (one wrapper per endpoint, one route per resource); that is the house style, not a copy.
const sameFileWhole = new Map();
for (const f of findings) if (f.kind === "whole" && f.o.file === f.n.file) sameFileWhole.set(f.n, (sameFileWhole.get(f.n) ?? 0) + 1);
for (let i = findings.length - 1; i >= 0; i--) if (findings[i].o.file === findings[i].n.file && (sameFileWhole.get(findings[i].n) ?? 0) >= 3) findings.splice(i, 1);
// keep the best match per new function and existing function pair, strongest first
const seen = new Set();
const out = findings.sort((a, b) => b.sim - a.sim || b.o.exported - a.o.exported).filter((f) => {
  const k = `${f.n.file}:${f.n.start}|${f.o.file}:${f.o.start}`;
  if (seen.has(k)) return false; seen.add(k); return true;
}).filter((f) => innermost.includes(f.n) || f.kind === "inline").slice(0, 25);
if (!out.length) { console.log("twins: no added code resembles an existing function"); process.exit(0); }
for (const f of out) console.log(`${f.n.file}:${f.n.start} ${f.n.name} ${f.kind === "inline" ? "contains code like" : "resembles"} ${f.o.exported ? "exported " : ""}${f.o.name} at ${f.o.file}:${f.o.start} (${f.sim.toFixed(2)})`);
process.exitCode = 1;
