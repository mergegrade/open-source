#!/usr/bin/env node
// mask-guard: lists catch blocks and .catch handlers that this change added and that hide a failure.
// Same rule as "check 2" (mg/error-masking) in the AI slop check design: a handler with no rethrow whose body is
// (a) empty, (b) only `return` of null / undefined / false / [] / {} / "" (or a bare return / continue), or
// (c) only console.* calls (optionally followed by such a return). `.catch(() => {})` and `.catch(() => null)` count.
// A handler that holds a comment explains itself and is not reported. Only handlers that start on lines this change
// added are reported (git diff against --base, plus untracked files). Test files are skipped.
//
// usage: node tools/mask-guard.mjs [--base <rev>] [--json]
// Needs the repository's own `typescript` package (resolved from the working directory).
import { execFileSync } from "node:child_process";
import { readFileSync, existsSync } from "node:fs";
import { createRequire } from "node:module";
import { join } from "node:path";

const args = process.argv.slice(2);
const base = args.includes("--base") ? args[args.indexOf("--base") + 1] : "HEAD";
const asJson = args.includes("--json");
const cwd = process.cwd();

let ts;
try { ts = createRequire(join(cwd, "package.json"))("typescript"); }
catch (error) { console.error(`mask-guard: cannot load the repository's typescript package (${error.message}); install dependencies first`); process.exit(2); }

const SOURCE = /\.(ts|tsx|mts|cts|js|mjs|cjs)$/;
const SKIP = /(^|\/)(node_modules|dist|build|coverage)\/|(^|\/)tests?\/|\.(test|spec)\.[cm]?[jt]sx?$|\.d\.ts$|^tools\/mask-guard\.mjs$/;
const git = (...a) => execFileSync("git", a, { cwd, encoding: "utf8", maxBuffer: 64 << 20 });

/** Added line numbers per file: from the diff against base, and every line of untracked files. */
function addedLines() {
  const added = new Map();
  let file = null;
  for (const line of git("diff", "-U0", "--no-color", "--no-ext-diff", base).split("\n")) {
    if (line.startsWith("+++ ")) { file = line.startsWith("+++ b/") ? line.slice(6) : null; continue; }
    const m = /^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@/.exec(line);
    if (!m || !file) continue;
    const start = Number(m[1]), count = m[2] === undefined ? 1 : Number(m[2]);
    if (!added.has(file)) added.set(file, new Set());
    for (let n = start; n < start + count; n++) added.get(file).add(n);
  }
  for (const f of git("ls-files", "--others", "--exclude-standard").split("\n").filter(Boolean)) {
    if (!existsSync(join(cwd, f))) continue;
    const n = readFileSync(join(cwd, f), "utf8").split("\n").length;
    added.set(f, new Set(Array.from({ length: n }, (_, i) => i + 1)));
  }
  return added;
}

function isSilentValue(e) {
  if (!e) return true; // bare `return;`
  while (ts.isParenthesizedExpression(e) || ts.isAsExpression(e)) e = e.expression;
  if (e.kind === ts.SyntaxKind.NullKeyword || e.kind === ts.SyntaxKind.FalseKeyword) return true;
  if (ts.isIdentifier(e) && e.text === "undefined") return true;
  if (ts.isVoidExpression(e)) return true;
  if (ts.isArrayLiteralExpression(e) && e.elements.length === 0) return true;
  if (ts.isObjectLiteralExpression(e) && e.properties.length === 0) return true;
  if ((ts.isStringLiteral(e) || ts.isNoSubstitutionTemplateLiteral(e)) && e.text === "") return true;
  return false;
}

function isConsoleCall(e) {
  while (ts.isAwaitExpression(e) || ts.isParenthesizedExpression(e)) e = e.expression;
  return ts.isCallExpression(e) && ts.isPropertyAccessExpression(e.expression)
    && ts.isIdentifier(e.expression.expression) && e.expression.expression.text === "console";
}

/** True when the node, outside nested functions, contains a throw. */
function rethrows(node) {
  let found = false;
  const visit = (n) => {
    if (found) return;
    if (ts.isThrowStatement(n)) { found = true; return; }
    if (ts.isFunctionLike(n)) return;
    ts.forEachChild(n, visit);
  };
  visit(node);
  return found;
}

/** Why a handler body hides the failure, or null when it does not (by this rule). */
function maskKind(body, text) {
  if (/\/\/|\/\*/.test(text)) return null; // a comment states the reason
  if (rethrows(body)) return null;
  if (!ts.isBlock(body)) { // arrow expression body
    if (isSilentValue(body)) return "returns an empty value";
    if (isConsoleCall(body)) return "only logs";
    return null;
  }
  const stmts = body.statements;
  if (stmts.length === 0) return "empty";
  let logs = 0;
  for (const s of stmts) {
    if (ts.isExpressionStatement(s) && isConsoleCall(s.expression)) { logs++; continue; }
    if (ts.isReturnStatement(s) && isSilentValue(s.expression)) continue;
    if (ts.isContinueStatement(s)) continue;
    return null;
  }
  return logs ? "only logs" : "returns an empty value";
}

function scan(file, lines) {
  const text = readFileSync(join(cwd, file), "utf8");
  const sf = ts.createSourceFile(file, text, ts.ScriptTarget.Latest, true, file.endsWith("x") ? ts.ScriptKind.TSX : undefined);
  const out = [];
  const lineOf = (pos) => sf.getLineAndCharacterOfPosition(pos).line + 1;
  const report = (node, body, what) => {
    const line = lineOf(node.getStart(sf));
    if (!lines.has(line)) return;
    const kind = maskKind(body, body.getFullText(sf));
    if (kind) out.push({ file, line, what, kind, code: text.slice(node.getStart(sf), node.getEnd()).replace(/\s+/g, " ").slice(0, 100) });
  };
  const visit = (n) => {
    if (ts.isCatchClause(n)) report(n, n.block, "catch");
    if (ts.isCallExpression(n) && ts.isPropertyAccessExpression(n.expression) && n.expression.name.text === "catch") {
      const h = n.arguments[0];
      if (h && (ts.isArrowFunction(h) || ts.isFunctionExpression(h))) report(n.expression.name, h.body, ".catch");
    }
    ts.forEachChild(n, visit);
  };
  visit(sf);
  return out;
}

const findings = [];
for (const [file, lines] of addedLines()) {
  if (!SOURCE.test(file) || SKIP.test(file) || !existsSync(join(cwd, file))) continue;
  findings.push(...scan(file, lines));
}
if (asJson) { console.log(JSON.stringify({ base, count: findings.length, findings })); process.exit(0); }
if (!findings.length) { console.log("mask-guard: no added handler hides a failure."); process.exit(0); }
for (const f of findings) console.log(`${f.file}:${f.line}  ${f.what} ${f.kind}  ${f.code}`);
console.log(`mask-guard: ${findings.length} added handler(s) hide a failure. Rethrow, return a typed error the caller can see, or add a one-line comment saying why hiding it is safe.`);
