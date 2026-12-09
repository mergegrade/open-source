// Rule-based variants of a JS/TS file for V1 (see PREREGISTRATION.md): I2, I3 (invariant) and
// D1–D6 (degradations). I1 (reformat) is Prettier, run by variants.mjs. Each transform returns
// the new text, or the input unchanged when the rule does not apply. The code is never run, so
// a rule only has to keep the file parseable and its maintainability change as described.
import ts from "typescript";

const kindOf = (path) =>
  /\.tsx$/.test(path) ? ts.ScriptKind.TSX : /\.ts$/.test(path) ? ts.ScriptKind.TS : /\.jsx$/.test(path) ? ts.ScriptKind.JSX : ts.ScriptKind.JS;

/** Parsed file plus a checker, so renames follow symbols rather than spelling. */
export function parse(path, text) {
  const fileName = `/x/${path.replace(/^.*\//, "")}`;
  const host = ts.createCompilerHost({ allowJs: true, noLib: true });
  const sf = ts.createSourceFile(fileName, text, ts.ScriptTarget.Latest, true, kindOf(path));
  host.getSourceFile = (name) => (name === fileName ? sf : undefined);
  host.fileExists = (name) => name === fileName;
  host.readFile = (name) => (name === fileName ? text : undefined);
  const program = ts.createProgram([fileName], { allowJs: true, noLib: true, noResolve: true, types: [] }, host);
  return { sf, checker: program.getTypeChecker() };
}

/** Applies [start, end, replacement] edits (non-overlapping) from the end backwards. */
export function applyEdits(text, edits) {
  let out = text;
  for (const [start, end, value] of [...edits].sort((a, b) => b[0] - a[0])) out = out.slice(0, start) + value + out.slice(end);
  return out;
}

/** Keeps the newlines of a span, dropping everything else: removed code leaves blank lines. */
export const blank = (s) => s.replace(/[^\n]/g, "");

function walk(node, visit) {
  visit(node);
  ts.forEachChild(node, (child) => walk(child, visit));
}

/** Every identifier in the file that refers to `symbol`. */
function referencesOf(sf, checker, symbol) {
  const out = [];
  walk(sf, (n) => {
    if (!ts.isIdentifier(n)) return;
    const shorthand = ts.isShorthandPropertyAssignment(n.parent) && n.parent.name === n;
    const target = shorthand ? checker.getShorthandAssignmentValueSymbol(n.parent) : checker.getSymbolAtLocation(n);
    if (target === symbol) out.push(n);
  });
  return out;
}

/** An edit renaming one identifier occurrence; a shorthand property keeps its key. */
function renameEdit(id, name) {
  if (ts.isShorthandPropertyAssignment(id.parent)) return [id.getStart(), id.end, `${id.text}: ${name}`];
  return [id.getStart(), id.end, name];
}

/** I2: the longest run of adjacent top-level function declarations, in reverse order. */
export function reorderFunctions(path, text) {
  const { sf } = parse(path, text);
  let best = [];
  let run = [];
  for (const s of sf.statements) {
    run = ts.isFunctionDeclaration(s) && s.body ? [...run, s] : [];
    if (run.length > best.length) best = run;
  }
  if (best.length < 2) return text;
  const pieces = best.map((s) => text.slice(s.getFullStart(), s.end));
  return text.slice(0, best[0].getFullStart()) + pieces.reverse().join("") + text.slice(best.at(-1).end);
}

/** I3: the leading import declarations sorted by their text, each slot keeping its trivia. */
export function sortImports(path, text) {
  const { sf } = parse(path, text);
  const imports = [];
  for (const s of sf.statements) {
    if (!ts.isImportDeclaration(s)) break;
    imports.push(s);
  }
  const texts = imports.map((s) => s.getText());
  const sorted = [...texts].sort();
  if (imports.length < 2 || sorted.every((t, i) => t === texts[i])) return text;
  return applyEdits(text, imports.map((s, i) => [s.getStart(), s.end, sorted[i]]));
}

/** A fresh name v1, v2, … not spelled anywhere in the file. */
function nameMaker(text, prefix = "v") {
  let n = 0;
  return () => {
    let name;
    do name = `${prefix}${++n}`;
    while (new RegExp(`\\b${name}\\b`).test(text));
    return name;
  };
}

const insideFunction = (n) => {
  for (let p = n.parent; p; p = p.parent) if (ts.isFunctionLike(p)) return true;
  return false;
};

/** D1: locals and parameters of 4+ characters renamed to v1, v2, …, by symbol. */
export function renameLocals(path, text) {
  const { sf, checker } = parse(path, text);
  const next = nameMaker(text);
  const edits = [];
  const seen = new Set();
  walk(sf, (n) => {
    const local = (ts.isVariableDeclaration(n) && insideFunction(n)) || ts.isParameter(n);
    if (!local || !ts.isIdentifier(n.name) || n.name.text.length < 4 || n.name.text === "this") return;
    const symbol = checker.getSymbolAtLocation(n.name);
    if (!symbol || seen.has(symbol)) return;
    seen.add(symbol);
    const name = next();
    for (const id of referencesOf(sf, checker, symbol)) edits.push(renameEdit(id, name));
  });
  return applyEdits(text, edits);
}

const numericInit = (d) =>
  d.initializer && (ts.isNumericLiteral(d.initializer) || (ts.isPrefixUnaryExpression(d.initializer) && ts.isNumericLiteral(d.initializer.operand)));

/** D2: top-level SCREAMING_CASE numeric constants inlined at their uses; declarations blanked. */
export function inlineConstants(path, text) {
  const { sf, checker } = parse(path, text);
  const edits = [];
  for (const s of sf.statements) {
    if (!ts.isVariableStatement(s) || s.modifiers?.some((m) => m.kind === ts.SyntaxKind.ExportKeyword)) continue;
    const [d, ...rest] = s.declarationList.declarations;
    if (rest.length || !ts.isIdentifier(d.name) || !/^[A-Z][A-Z0-9_]*$/.test(d.name.text) || !numericInit(d)) continue;
    const symbol = checker.getSymbolAtLocation(d.name);
    const uses = referencesOf(sf, checker, symbol).filter((id) => id !== d.name);
    if (uses.length === 0) continue;
    const literal = d.initializer.getText();
    edits.push([s.getStart(), s.end, blank(s.getText())]);
    for (const id of uses) edits.push(renameEdit(id, literal));
  }
  return applyEdits(text, edits);
}

/** Every comment range in the file, found from each node's leading and trailing trivia. */
function commentRanges(sf, text) {
  const ranges = new Map();
  const add = (list) => list?.forEach((r) => ranges.set(r.pos, r));
  walk(sf, (n) => {
    add(ts.getLeadingCommentRanges(text, n.getFullStart()));
    add(ts.getTrailingCommentRanges(text, n.end));
  });
  add(ts.getLeadingCommentRanges(text, sf.endOfFileToken.getFullStart()));
  return [...ranges.values()];
}

/** D3: comment text removed, line breaks kept. */
export function stripComments(path, text) {
  const { sf } = parse(path, text);
  return applyEdits(text, commentRanges(sf, text).map((r) => [r.pos, r.end, blank(text.slice(r.pos, r.end))]));
}

/** D4: every catch body emptied (its lines left blank). */
export function swallowErrors(path, text) {
  const { sf } = parse(path, text);
  const edits = [];
  walk(sf, (n) => {
    if (!ts.isCatchClause(n)) return;
    const b = n.block;
    edits.push([b.getStart() + 1, b.end - 1, blank(text.slice(b.getStart() + 1, b.end - 1))]);
  });
  return applyEdits(text, dropNested(edits));
}

/** Keeps the outermost of nested edits (an emptied outer catch already removes inner ones). */
function dropNested(edits) {
  const sorted = [...edits].sort((a, b) => a[0] - b[0]);
  const out = [];
  for (const e of sorted) if (!out.length || e[0] >= out.at(-1)[1]) out.push(e);
  return out;
}

/** D5: one small top-level function cloned; the second half of its call sites use the clone. */
export function duplicateFunction(path, text) {
  const { sf, checker } = parse(path, text);
  const lines = text.split("\n").length;
  let best = null;
  for (const s of sf.statements) {
    if (!ts.isFunctionDeclaration(s) || !s.name || !s.body) continue;
    const span = text.slice(s.getStart(), s.end).split("\n").length;
    if (span < 3 || span > lines * 0.1) continue;
    const symbol = checker.getSymbolAtLocation(s.name);
    const calls = referencesOf(sf, checker, symbol).filter((id) => ts.isCallExpression(id.parent) && id.parent.expression === id);
    if (calls.length >= 2 && (!best || calls.length > best.calls.length)) best = { s, calls };
  }
  if (!best) return text;
  const clone = nameMaker(text, `${best.s.name.text}Copy`)().replace(/1$/, "");
  const cloneText = text.slice(best.s.getStart(), best.s.end).replace(new RegExp(`\\bfunction\\s+${best.s.name.text}\\b`), `function ${clone}`);
  const half = best.calls.slice(Math.ceil(best.calls.length / 2));
  return applyEdits(text, [[best.s.end, best.s.end, `\n\n${cloneText}`], ...half.map((id) => [id.getStart(), id.end, clone])]);
}

const ANNOTATED = (n) => ts.isParameter(n) || ts.isVariableDeclaration(n) || ts.isPropertyDeclaration(n) || ts.isFunctionLike(n);

/** Inside a type declaration (interface, type alias, type literal): types, not value annotations. */
const inTypeDeclaration = (n) => {
  for (let p = n.parent; p; p = p.parent) if (ts.isInterfaceDeclaration(p) || ts.isTypeAliasDeclaration(p) || ts.isTypeLiteralNode(p)) return true;
  return false;
};

/** D6 (TypeScript only): annotations on values become `any`, `as T` becomes `as any`. */
export function weakenTypes(path, text) {
  if (!/\.tsx?$/.test(path)) return text;
  const { sf } = parse(path, text);
  const edits = [];
  walk(sf, (n) => {
    if (ANNOTATED(n) && !inTypeDeclaration(n) && n.type && n.type.kind !== ts.SyntaxKind.AnyKeyword) edits.push([n.type.getStart(), n.type.end, "any"]);
    if (ts.isAsExpression(n) && n.type.getText() !== "const" && n.type.kind !== ts.SyntaxKind.AnyKeyword) edits.push([n.type.getStart(), n.type.end, "any"]);
  });
  return applyEdits(text, dropNested(edits));
}

export const JS_TRANSFORMS = {
  I2: reorderFunctions,
  I3: sortImports,
  D1: renameLocals,
  D2: inlineConstants,
  D3: stripComments,
  D4: swallowErrors,
  D5: duplicateFunction,
  D6: weakenTypes,
};
