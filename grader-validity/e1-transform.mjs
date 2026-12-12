// E1 (E1-PREREGISTRATION.md): mechanical, form-only transforms of a JS/TS file. No LLM.
//   N1 reformat (Prettier), N2 reorder top-level function declarations, S1 move the bottom half of
//   them to a sibling file, P1 rename locals and parameters to v1, v2, … (positive control).
// TypeScript and Prettier are pinned outside the repository (E1_TOOLS, default ~/Programming/e1-tools:
// typescript 5.9.3, prettier 3.6.2).
//   node e1-transform.mjs <file> <out-dir>   → writes the variants and prints a JSON report
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { homedir } from "node:os";
import { basename, extname, join } from "node:path";

const tools = createRequire(join(process.env.E1_TOOLS ?? join(homedir(), "Programming/e1-tools"), "package.json"));
const ts = tools("typescript");
const prettier = tools("prettier");

export const SEED = 20261212;

/** mulberry32 */
export function rng(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** A seeded permutation of 0..n-1 that is never the identity (n ≥ 2). */
export function permutation(n, seed = SEED) {
  const next = rng(seed);
  const p = [...Array(n).keys()];
  for (let i = n - 1; i > 0; i--) {
    const j = Math.floor(next() * (i + 1));
    [p[i], p[j]] = [p[j], p[i]];
  }
  if (p.every((v, i) => v === i)) p.push(p.shift());
  return p;
}

function kind(path) {
  const e = extname(path);
  return e === ".tsx" ? ts.ScriptKind.TSX : e === ".jsx" ? ts.ScriptKind.JSX : /\.(ts|mts|cts)$/.test(e) ? ts.ScriptKind.TS : ts.ScriptKind.JS;
}

export function parse(path, text) {
  return ts.createSourceFile(path, text, ts.ScriptTarget.Latest, true, kind(path));
}

/** Syntax errors of a file (none = it reparses). */
export function syntaxErrors(path, text) {
  const sf = parse(path, text);
  return sf.parseDiagnostics.map((d) => ts.flattenDiagnosticMessageText(d.messageText, "\n"));
}

const hasModifier = (node, k) => (ts.canHaveModifiers(node) ? ts.getModifiers(node) ?? [] : []).some((m) => m.kind === k);

function bindingNames(name, out) {
  if (ts.isIdentifier(name)) out.push(name.text);
  else for (const e of name.elements) if (!ts.isOmittedExpression(e)) bindingNames(e.name, out);
}

/** The module's exported names (`*:<module>` for `export * from`). */
export function exportedNames(path, text) {
  const sf = parse(path, text);
  const out = [];
  for (const s of sf.statements) {
    if (ts.isExportDeclaration(s)) {
      if (!s.exportClause) out.push(`*:${s.moduleSpecifier?.text}`);
      else if (ts.isNamedExports(s.exportClause)) for (const e of s.exportClause.elements) out.push(e.name.text);
      else out.push(s.exportClause.name.text);
    } else if (ts.isExportAssignment(s)) out.push("default");
    else if (hasModifier(s, ts.SyntaxKind.ExportKeyword)) {
      if (hasModifier(s, ts.SyntaxKind.DefaultKeyword)) out.push("default");
      else if (ts.isVariableStatement(s)) for (const d of s.declarationList.declarations) bindingNames(d.name, out);
      else if (s.name) out.push(s.name.text);
    }
  }
  return [...new Set(out)].sort();
}

const isFnInit = (d) => d.initializer && (ts.isArrowFunction(d.initializer) || ts.isFunctionExpression(d.initializer));

/** Top-level functions: function declarations with a body, and `const f = () => …` / function expressions. */
export function topLevelFunctions(path, text) {
  const sf = parse(path, text);
  return sf.statements.filter(
    (s) =>
      (ts.isFunctionDeclaration(s) && s.body && s.name) ||
      (ts.isVariableStatement(s) && s.declarationList.declarations.length === 1 && isFnInit(s.declarationList.declarations[0])),
  ).length;
}

/** Movable items: named, non-default function declarations with a body, with their overloads and JSDoc. */
export function movable(sf) {
  const items = [];
  const st = sf.statements;
  for (let i = 0; i < st.length; i++) {
    const s = st[i];
    if (!ts.isFunctionDeclaration(s) || !s.body || !s.name || hasModifier(s, ts.SyntaxKind.DefaultKeyword)) continue;
    let first = i;
    while (first > 0 && ts.isFunctionDeclaration(st[first - 1]) && !st[first - 1].body && st[first - 1].name?.text === s.name.text) first--;
    const head = st[first];
    const start = head.jsDoc?.length ? head.jsDoc[0].getStart(sf) : head.getStart(sf);
    items.push({ name: s.name.text, start, end: s.end, exported: hasModifier(s, ts.SyntaxKind.ExportKeyword), node: s, declStart: head.getStart(sf) });
  }
  return items;
}

function replaceSpans(text, edits) {
  let out = text;
  for (const e of [...edits].sort((a, b) => b.start - a.start)) out = out.slice(0, e.start) + e.text + out.slice(e.end);
  return out;
}

// ---- N1 ---------------------------------------------------------------------------------------

export function longestLine(text) {
  return Math.max(...text.split("\n").map((l) => l.length));
}

/** Prettier at width 120; if that leaves the file unchanged (it is already laid out at 120), width 80. */
export async function n1(path, text) {
  const e = extname(path);
  const parser = /\.(ts|tsx|mts|cts)$/.test(e) ? "typescript" : "babel";
  const norm = (t) => t.replace(/\n{3,}/g, "\n\n");
  let width = 120;
  let out = norm(await prettier.format(text, { parser, printWidth: width, filepath: path }));
  if (out === text) {
    width = 80;
    out = norm(await prettier.format(text, { parser, printWidth: width, filepath: path }));
  }
  return { text: out, width };
}

// ---- N2 ---------------------------------------------------------------------------------------

export function n2(path, text, seed = SEED) {
  const sf = parse(path, text);
  const items = movable(sf);
  if (items.length < 2) return { skip: "n2_skip: fewer than 2 movable functions" };
  const p = permutation(items.length, seed);
  const edits = items.map((it, i) => ({ start: it.start, end: it.end, text: text.slice(items[p[i]].start, items[p[i]].end) }));
  return { text: replaceSpans(text, edits), moved: items.length };
}

// ---- S1 ---------------------------------------------------------------------------------------

function topLevelDeclared(sf) {
  const out = new Map();
  for (const s of sf.statements) {
    if (ts.isVariableStatement(s)) {
      const names = [];
      for (const d of s.declarationList.declarations) bindingNames(d.name, names);
      for (const n of names) out.set(n, s);
    } else if ((ts.isFunctionDeclaration(s) || ts.isClassDeclaration(s) || ts.isEnumDeclaration(s) || ts.isInterfaceDeclaration(s) || ts.isTypeAliasDeclaration(s) || ts.isModuleDeclaration(s)) && s.name && ts.isIdentifier(s.name)) {
      out.set(s.name.text, s);
    }
  }
  return out;
}

function identifiersIn(node, out = new Set()) {
  if (ts.isIdentifier(node)) out.add(node.text);
  node.forEachChild((c) => {
    identifiersIn(c, out);
  });
  return out;
}

/** Relative-import style of the file: extension to append ("" or ".js"/".mjs"). */
function importSuffix(sf, path) {
  if (extname(path) === ".mjs") return ".mjs";
  const rel = sf.statements.filter((s) => ts.isImportDeclaration(s) && /^\.\.?\//.test(s.moduleSpecifier.text)).map((s) => s.moduleSpecifier.text);
  return rel.some((m) => /\.js$/.test(m)) ? ".js" : "";
}

export function partPath(path) {
  const e = extname(path);
  return join(path.slice(0, -basename(path).length), `${basename(path, e)}_part${e}`).replace(/^\.\//, "");
}

export function s1(path, text) {
  const sf = parse(path, text);
  const items = movable(sf);
  if (items.length < 2) return { skip: "s1_skip: fewer than 2 movable functions" };
  const moved = items.slice(items.length - Math.floor(items.length / 2));
  const movedNames = new Set(moved.map((m) => m.name));
  const stem = basename(path, extname(path));
  const suffix = importSuffix(sf, path);
  const partSpec = `./${stem}_part${suffix}`;
  const mainSpec = `./${stem}${suffix}`;
  const declared = topLevelDeclared(sf);
  // Top-level names of the original that the moved code uses and that stay behind.
  const used = new Set();
  for (const m of moved) for (const id of identifiersIn(m.node)) if (declared.has(id) && !movedNames.has(id)) used.add(id);
  const needed = [...used].sort();
  // Original: drop the moved functions, import them back, re-export the exported ones, export what the part needs.
  const edits = moved.map((m) => ({ start: m.start, end: text[m.end] === "\n" ? m.end + 1 : m.end, text: "" }));
  const addedExports = [];
  for (const n of needed) {
    const s = declared.get(n);
    if (!hasModifier(s, ts.SyntaxKind.ExportKeyword)) {
      if (!edits.some((e) => e.start === s.getStart(sf) && e.end === s.getStart(sf))) edits.push({ start: s.getStart(sf), end: s.getStart(sf), text: "export " });
      addedExports.push(n);
    }
  }
  const imports = sf.statements.filter((s) => ts.isImportDeclaration(s) || ts.isImportEqualsDeclaration(s));
  const at = imports.length ? imports[imports.length - 1].end : 0;
  const names = moved.map((m) => m.name);
  const reexport = moved.filter((m) => m.exported).map((m) => m.name);
  const block = `import { ${names.join(", ")} } from "${partSpec}";\n${reexport.length ? `export { ${reexport.join(", ")} };\n` : ""}`;
  edits.push({ start: at, end: at, text: at === 0 ? block : `\n${block}` });
  const main = replaceSpans(text, edits).replace(/\n{3,}/g, "\n\n");
  // Part: the original's imports, the names it needs from the original, the moved functions (exported).
  const head = imports.map((s) => text.slice(s.getStart(sf), s.end)).join("\n");
  const bodies = moved.map((m) => {
    const t = text.slice(m.start, m.end);
    if (m.exported) return t;
    // Insert `export ` before each declaration of the group (overloads and implementation).
    let out = t;
    const decls = sf.statements.filter((s) => ts.isFunctionDeclaration(s) && s.name?.text === m.name && s.getStart(sf) >= m.start && s.end <= m.end);
    for (const d of [...decls].reverse()) {
      const off = d.getStart(sf) - m.start;
      out = out.slice(0, off) + "export " + out.slice(off);
    }
    return out;
  });
  const part = [head, needed.length ? `import { ${needed.join(", ")} } from "${mainSpec}";` : "", "", bodies.join("\n\n"), ""].filter((x, i) => x !== "" || i >= 2).join("\n");
  return { main, part, partPath: partPath(path), moved: names.length, addedExports };
}

// ---- P1 ---------------------------------------------------------------------------------------

const FUNCTION_LIKE = new Set([
  ts.SyntaxKind.FunctionDeclaration, ts.SyntaxKind.FunctionExpression, ts.SyntaxKind.ArrowFunction, ts.SyntaxKind.MethodDeclaration,
  ts.SyntaxKind.Constructor, ts.SyntaxKind.GetAccessor, ts.SyntaxKind.SetAccessor,
]);

function enclosingFunction(node) {
  for (let n = node.parent; n; n = n.parent) if (FUNCTION_LIKE.has(n.kind)) return n;
  return null;
}

export function p1(path, text) {
  const host = ts.createCompilerHost({ allowJs: true, noResolve: true });
  const sf0 = parse(path, text);
  host.getSourceFile = (f) => (f === path ? sf0 : undefined);
  host.fileExists = (f) => f === path;
  host.readFile = (f) => (f === path ? text : undefined);
  const program = ts.createProgram([path], { allowJs: true, noResolve: true, noLib: true, jsx: ts.JsxEmit.Preserve }, host);
  const checker = program.getTypeChecker();
  const sf = program.getSourceFile(path);
  const existing = identifiersIn(sf);
  const renames = new Map();
  let n = 0;
  const fresh = () => {
    let name;
    do name = `v${++n}`;
    while (existing.has(name));
    return name;
  };
  const declare = (id) => {
    const sym = checker.getSymbolAtLocation(id);
    if (sym && !renames.has(sym) && id.text !== "this") renames.set(sym, fresh());
  };
  const visit = (node) => {
    if (ts.isParameter(node) && ts.isIdentifier(node.name) && !(ts.getModifiers(node) ?? []).length && enclosingFunction(node.name) === node.parent) declare(node.name);
    if (ts.isVariableDeclaration(node) && ts.isIdentifier(node.name) && enclosingFunction(node)) declare(node.name);
    node.forEachChild(visit);
  };
  visit(sf);
  const edits = [];
  const walk = (node) => {
    if (ts.isIdentifier(node)) {
      const parent = node.parent;
      if (ts.isShorthandPropertyAssignment(parent) && parent.name === node) {
        const sym = checker.getShorthandAssignmentValueSymbol(parent);
        if (sym && renames.has(sym)) edits.push({ start: node.getStart(sf), end: node.end, text: `${node.text}: ${renames.get(sym)}` });
      } else {
        const sym = checker.getSymbolAtLocation(node);
        const isPropName = (ts.isPropertyAccessExpression(parent) && parent.name === node) || (ts.isPropertyAssignment(parent) && parent.name === node) || (ts.isBindingElement(parent) && parent.propertyName === node);
        if (sym && renames.has(sym) && !isPropName) edits.push({ start: node.getStart(sf), end: node.end, text: renames.get(sym) });
      }
    }
    node.forEachChild(walk);
  };
  walk(sf);
  if (!edits.length) return { skip: "p1_skip: no locals or parameters" };
  return { text: replaceSpans(text, edits), renamed: renames.size };
}

// ---- driver -----------------------------------------------------------------------------------

function check(path, before, variants) {
  // variants: [{path, text}]; reparse each; exported set (union over files, minus the part module's own
  // re-export plumbing) must equal the original's, plus names exported only for the part file.
  for (const v of variants) {
    const errs = syntaxErrors(v.path, v.text);
    if (errs.length) return `syntax: ${errs[0]}`;
  }
  return null;
}

export async function transformAll(path, text) {
  const report = { path, lines: text.split("\n").length, functions: topLevelFunctions(path, text) };
  const exp0 = exportedNames(path, text);
  const out = {};
  const run = async (id, fn) => {
    try {
      const r = await fn();
      if (r.skip) return (report[id] = { status: r.skip.split(":")[0], reason: r.skip });
      const files = r.part ? [{ path, text: r.main }, { path: r.partPath, text: r.part }] : [{ path, text: r.text }];
      const err = check(path, text, files);
      if (err) return (report[id] = { status: "failed", reason: err });
      const exp1 = exportedNames(path, files[0].text);
      const expected = [...new Set([...exp0, ...(r.addedExports ?? [])])].sort();
      if (JSON.stringify(exp1) !== JSON.stringify(expected)) return (report[id] = { status: "failed", reason: `exports changed: ${JSON.stringify(exp0)} -> ${JSON.stringify(exp1)}` });
      if (files[0].text === text) return (report[id] = { status: "failed", reason: "no change" });
      out[id] = files;
      report[id] = { status: "ok", ...(r.width ? { width: r.width } : {}), ...(r.moved ? { moved: r.moved } : {}), ...(r.renamed ? { renamed: r.renamed } : {}), ...(r.addedExports ? { added_exports: r.addedExports.length } : {}) };
    } catch (err) {
      report[id] = { status: "failed", reason: String(err.message ?? err).split("\n")[0].slice(0, 200) };
    }
  };
  await run("N1", () => n1(path, text));
  await run("N2", () => n2(path, text));
  await run("S1", () => s1(path, text));
  await run("P1", () => p1(path, text));
  return { report, out };
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const [file, outDir, relPath] = process.argv.slice(2);
  const path = relPath ?? basename(file);
  const text = readFileSync(file, "utf8");
  if (outDir === "--count") {
    console.log(JSON.stringify({ functions: topLevelFunctions(path, text), syntax: syntaxErrors(path, text).length }));
  } else {
    const { report, out } = await transformAll(path, text);
    for (const [id, files] of Object.entries(out)) {
      for (const [i, f] of files.entries()) {
        const target = join(outDir, id, i === 0 ? "main" : "part", f.path);
        mkdirSync(target.slice(0, -basename(target).length), { recursive: true });
        writeFileSync(target, f.text);
      }
    }
    console.log(JSON.stringify(report));
  }
}
