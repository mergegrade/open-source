// M (M-PREREGISTRATION.md): the "move group" file that is scored in place of a split.
//
// A file A and the files its code moved to are joined back into one virtual file at A's path:
// A's text first, then each other member's text in path order. Imports between members are
// dropped (the names are now in the same file), an import that repeats one already kept is
// dropped, and each member's remaining imports are moved up to just after A's last import.
// Nothing else is changed, so the virtual file holds exactly the code of the group.
//
//   node move-group.mjs <primary-path> <primary-file> [<member-path> <member-file> ...]
//   → the virtual file on stdout
import { readFileSync } from "node:fs";
import { dirname, join, normalize } from "node:path";
import ts from "typescript";

const JS_EXT = /\.(ts|tsx|js|jsx|mjs|cjs)$/;

const stem = (p) => normalize(p).replace(/\.(ts|tsx|js|jsx|mjs|cjs|py)$/, "").replace(/\/index$/, "");

/** Whether a relative module specifier, written in `fromPath`, names one of `members` (paths). */
export function jsSpecifierHits(fromPath, spec, members) {
  if (!/^\.\.?\//.test(spec)) return false;
  const target = stem(join(dirname(fromPath), spec));
  return members.some((m) => stem(m) === target);
}

/** Whether a Python import (`from X import …` module text, or `import X`) names one of `members`. */
export function pyModuleHits(fromPath, mod, members) {
  let rel;
  const dots = mod.match(/^\.+/)?.[0].length ?? 0;
  if (dots) {
    let dir = dirname(fromPath);
    for (let i = 1; i < dots; i++) dir = dirname(dir);
    rel = join(dir, mod.slice(dots).replaceAll(".", "/"));
  } else {
    rel = mod.replaceAll(".", "/");
  }
  return members.some((m) => {
    const s = stem(m);
    return dots ? s === normalize(rel) : s === rel || s.endsWith(`/${rel}`);
  });
}

/** Top-level import statements of a TS/JS file: [{start, end, text, spec}]. */
function jsImports(path, text) {
  const kind = /\.tsx$/.test(path) ? ts.ScriptKind.TSX : /\.jsx$/.test(path) ? ts.ScriptKind.JSX : /\.(js|mjs|cjs)$/.test(path) ? ts.ScriptKind.JS : ts.ScriptKind.TS;
  const sf = ts.createSourceFile(path, text, ts.ScriptTarget.Latest, true, kind);
  const out = [];
  for (const s of sf.statements) {
    let spec = null;
    if (ts.isImportDeclaration(s) && ts.isStringLiteral(s.moduleSpecifier)) spec = s.moduleSpecifier.text;
    else if (ts.isExportDeclaration(s) && s.moduleSpecifier && ts.isStringLiteral(s.moduleSpecifier)) spec = s.moduleSpecifier.text;
    else if (ts.isImportEqualsDeclaration(s) && ts.isExternalModuleReference(s.moduleReference) && ts.isStringLiteral(s.moduleReference.expression)) spec = s.moduleReference.expression.text;
    else if (ts.isVariableStatement(s) && s.declarationList.declarations.length === 1) {
      const init = s.declarationList.declarations[0].initializer;
      if (init && ts.isCallExpression(init) && ts.isIdentifier(init.expression) && init.expression.text === "require" && init.arguments.length === 1 && ts.isStringLiteral(init.arguments[0])) spec = init.arguments[0].text;
    }
    if (spec === null) continue;
    let end = s.end;
    if (text[end] === "\n") end++;
    out.push({ start: s.getStart(sf), end, text: text.slice(s.getStart(sf), s.end), spec });
  }
  return out;
}

/** Top-level import statements of a Python file (with parenthesised or backslash continuations). */
function pyImports(text) {
  const lines = text.split("\n");
  const offsets = [];
  let o = 0;
  for (const l of lines) {
    offsets.push(o);
    o += l.length + 1;
  }
  const out = [];
  for (let i = 0; i < lines.length; i++) {
    const m = lines[i].match(/^(from\s+(\S+)\s+import\b|import\s+(\S+))/);
    if (!m) continue;
    let j = i;
    let depth = (lines[i].match(/\(/g) ?? []).length - (lines[i].match(/\)/g) ?? []).length;
    while (j + 1 < lines.length && (depth > 0 || /\\\s*$/.test(lines[j]))) {
      j++;
      depth += (lines[j].match(/\(/g) ?? []).length - (lines[j].match(/\)/g) ?? []).length;
    }
    const start = offsets[i];
    const end = j + 1 < lines.length ? offsets[j + 1] : text.length;
    const mods = m[2] ? [m[2]] : lines.slice(i, j + 1).join(" ").replace(/^import\s+/, "").split(",").map((x) => x.trim().split(/\s+/)[0]);
    out.push({ start, end, text: text.slice(start, end).replace(/\n$/, ""), spec: mods, py: true });
    i = j;
  }
  return out;
}

const norm = (s) => s.replace(/\s+/g, " ").trim();

/**
 * The virtual file of a move group.
 * @param {{path: string, text: string}} primary  the file the code moved out of (A), at the head
 * @param {{path: string, text: string}[]} others the files the code moved to
 */
export function groupFile(primary, others) {
  const members = [primary, ...[...others].sort((a, b) => a.path.localeCompare(b.path))];
  const paths = members.map((m) => m.path);
  const isPy = primary.path.endsWith(".py");
  const importsOf = (m) => (isPy ? pyImports(m.text) : JS_EXT.test(m.path) ? jsImports(m.path, m.text) : []);
  const intra = (m, imp) => {
    const otherPaths = paths.filter((p) => p !== m.path);
    if (imp.py) return imp.spec.some((mod) => pyModuleHits(m.path, mod, otherPaths));
    return jsSpecifierHits(m.path, imp.spec, otherPaths);
  };
  const kept = new Set();
  /** `m`'s text without any of its imports (the kept ones are hoisted by the caller). */
  const withoutImports = (m, imps) => {
    let t = m.text;
    for (const imp of [...imps].reverse()) t = t.slice(0, imp.start) + t.slice(imp.end);
    return t;
  };
  // Primary: keep its own imports in place, minus those of other members.
  const pImps = importsOf(primary);
  let pText = primary.text;
  for (const imp of [...pImps].reverse()) {
    if (intra(primary, imp)) pText = pText.slice(0, imp.start) + pText.slice(imp.end);
    else kept.add(norm(imp.text));
  }
  const hoisted = [];
  const bodies = [];
  for (const m of members.slice(1)) {
    const imps = importsOf(m);
    const keep = [];
    for (const imp of imps) {
      if (intra(m, imp) || kept.has(norm(imp.text))) continue;
      kept.add(norm(imp.text));
      keep.push(imp.text);
    }
    hoisted.push(...keep);
    bodies.push(withoutImports(m, imps).replace(/^\s*\n/, "").replace(/\s+$/, ""));
  }
  // Insert hoisted imports after the primary's last remaining import (or at the top).
  const remaining = importsOf({ path: primary.path, text: pText });
  const at = remaining.length ? remaining[remaining.length - 1].end : 0;
  const block = hoisted.length ? hoisted.join("\n") + "\n" : "";
  const head = pText.slice(0, at) + (at > 0 && pText[at - 1] !== "\n" ? "\n" : "") + block + pText.slice(at);
  return [head.replace(/\s+$/, ""), ...bodies.filter(Boolean)].join("\n\n").replace(/\n{3,}/g, "\n\n") + "\n";
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const args = process.argv.slice(2);
  if (args.length < 2 || args.length % 2) throw new Error("usage: node move-group.mjs <path> <file> [<path> <file> ...]");
  const items = [];
  for (let i = 0; i < args.length; i += 2) items.push({ path: args[i], text: readFileSync(args[i + 1], "utf8") });
  process.stdout.write(groupFile(items[0], items.slice(1)));
}
