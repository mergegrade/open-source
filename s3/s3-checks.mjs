// S3 stage 1, the two candidate checks (PREREGISTRATION-S3.md, "The candidate checks"): unfinished
// change (U1 old function still used, U2 new export nobody uses) and mixed purpose (M). Stand-alone,
// attached to nothing in the product. Sources are parsed, never executed.
//
//   runChecks({ dir, tracked, changes, before, isSource, isTest }) → [{ rule, path, line, ... }]
//     dir      the repository's text files at the graded commit
//     tracked  every path of that commit
//     changes  the graded diff: [{ status: A|M|R|D, path, old }]
//     before   path → the text at the base (for M, R and D)
import { spawnSync } from "node:child_process";
import { existsSync, readFileSync, statSync } from "node:fs";
import { createRequire } from "node:module";
import { join, posix } from "node:path";

const ANALYZER = join(import.meta.dirname, "../../analyzer-deploy");
const ts = createRequire(join(ANALYZER, "package.json"))("typescript");
const { resolveJs } = await import(join(ANALYZER, "src/import-resolve.mjs"));

export const JS = /\.(ts|tsx|mts|cts|js|jsx|mjs|cjs)$/;
export const PY = /\.py$/;
/** Files whose text is never searched: media, archives, lock files and minified bundles. */
export const NOT_TEXT = /\.(png|jpe?g|gif|webp|avif|ico|icns|bmp|tiff?|psd|svg|mp[34]|wav|ogg|flac|webm|mov|avi|woff2?|ttf|otf|eot|pdf|zip|gz|tgz|bz2|xz|7z|rar|jar|war|class|so|dylib|dll|exe|bin|dat|db|sqlite3?|wasm|pyc|npy|npz|pkl|parquet|onnx|pt|pth|h5|safetensors|gguf|map|snap|lock|min\.js|min\.css)$|(^|\/)(package-lock\.json|pnpm-lock\.yaml|npm-shrinkwrap\.json)$/i;
const MAX_TEXT = 1024 * 1024;
const MIXED_FILES = 2;
const MIXED_SHARE = 0.2;

// ---- facts about a JavaScript or TypeScript file ----

const kindOf = (path) => (/\.tsx$/.test(path) ? ts.ScriptKind.TSX : /\.[mc]?ts$/.test(path) ? ts.ScriptKind.TS : ts.ScriptKind.JSX);
const parse = (path, text) => ts.createSourceFile(path, text, ts.ScriptTarget.Latest, true, kindOf(path));
const lineAt = (sf, pos) => sf.getLineAndCharacterOfPosition(pos).line + 1;
const has = (node, kind) => (ts.canHaveModifiers(node) ? (ts.getModifiers(node) ?? []) : []).some((m) => m.kind === kind);

function declKind(node) {
  if (ts.isFunctionDeclaration(node)) return "function";
  if (ts.isClassDeclaration(node)) return "class";
  if (ts.isInterfaceDeclaration(node) || ts.isTypeAliasDeclaration(node)) return "type";
  if (ts.isEnumDeclaration(node)) return "enum";
  return null;
}

function jsDecls(sf) {
  const decls = [];
  const add = (node, name, kind) => decls.push({ name, kind, line: lineAt(sf, node.getStart(sf)), start: lineAt(sf, node.getStart(sf)), end: lineAt(sf, node.end), decorated: ts.canHaveDecorators(node) && !!ts.getDecorators(node)?.length,
    exported: has(node, ts.SyntaxKind.ExportKeyword), isDefault: has(node, ts.SyntaxKind.DefaultKeyword) });
  for (const node of sf.statements) {
    const kind = declKind(node);
    if (kind && node.name) add(node, node.name.text, kind);
    else if (ts.isVariableStatement(node)) {
      for (const d of node.declarationList.declarations) {
        if (!ts.isIdentifier(d.name)) continue;
        const fn = d.initializer && (ts.isArrowFunction(d.initializer) || ts.isFunctionExpression(d.initializer));
        add(node, d.name.text, fn ? "function" : "const");
      }
    }
  }
  return decls;
}

/** Imports (static, dynamic-free), re-exports and `export { a }` lists of a file. */
function jsLinks(sf, decls) {
  const imports = [], reexports = [];
  const byName = new Map(decls.map((d) => [d.name, d]));
  for (const node of sf.statements) {
    if (ts.isImportDeclaration(node) && ts.isStringLiteral(node.moduleSpecifier)) {
      const from = node.moduleSpecifier.text, line = lineAt(sf, node.getStart(sf)), c = node.importClause;
      if (c?.name) imports.push({ name: "default", local: c.name.text, from, line });
      if (c?.namedBindings && ts.isNamespaceImport(c.namedBindings)) imports.push({ name: "*", local: c.namedBindings.name.text, from, line });
      else if (c?.namedBindings) for (const e of c.namedBindings.elements) imports.push({ name: (e.propertyName ?? e.name).text, local: e.name.text, from, line: lineAt(sf, e.getStart(sf)) });
    } else if (ts.isExportDeclaration(node)) {
      const from = node.moduleSpecifier && ts.isStringLiteral(node.moduleSpecifier) ? node.moduleSpecifier.text : null;
      if (!node.exportClause || ts.isNamespaceExport(node.exportClause)) reexports.push({ name: "*", from });
      else for (const e of node.exportClause.elements) {
        const name = (e.propertyName ?? e.name).text;
        if (from) reexports.push({ name, from });
        else if (byName.has(name)) { byName.get(name).exported = true; byName.get(name).isDefault ||= e.name.text === "default"; }
      }
    } else if (ts.isExportAssignment(node) && ts.isIdentifier(node.expression) && byName.has(node.expression.text)) Object.assign(byName.get(node.expression.text), { exported: true, isDefault: true });
  }
  return { imports, reexports };
}

export function jsFacts(path, text) {
  const sf = parse(path, text);
  const decls = jsDecls(sf);
  const uses = [];
  const visit = (node) => {
    if (ts.isIdentifier(node)) {
      const p = node.parent;
      const declared = p.name === node && !ts.isPropertyAccessExpression(p) && !ts.isShorthandPropertyAssignment(p);
      const link = ts.isImportSpecifier(p) || ts.isImportClause(p) || ts.isNamespaceImport(p) || ts.isExportSpecifier(p);
      if (!declared && !link) uses.push([ts.isPropertyAccessExpression(p) && p.name === node ? `.${node.text}` : node.text, lineAt(sf, node.getStart(sf))]);
    }
    ts.forEachChild(node, visit);
  };
  visit(sf);
  return { decls, ...jsLinks(sf, decls), uses, listed: [] };
}

// ---- token comparison (M) ----

const DROPPED = new Set([ts.SyntaxKind.SemicolonToken, ts.SyntaxKind.EndOfFileToken]);
const CLOSERS = new Set([ts.SyntaxKind.CloseParenToken, ts.SyntaxKind.CloseBracketToken, ts.SyntaxKind.CloseBraceToken, ts.SyntaxKind.GreaterThanToken]);

/** The tokens of one node without layout: comments, semicolons, trailing commas, the quote style,
 *  the parentheses of a lone arrow parameter or around JSX, and the space in JSX text do not count. */
function tokens(node, sf, out = []) {
  const kids = node.getChildren(sf);
  if (ts.isJSDoc?.(node) || (node.kind >= ts.SyntaxKind.FirstJSDocNode && node.kind <= ts.SyntaxKind.LastJSDocNode)) return out;
  if (ts.isParenthesizedExpression(node) && (ts.isJsxElement(node.expression) || ts.isJsxSelfClosingElement(node.expression) || ts.isJsxFragment(node.expression))) return tokens(node.expression, sf, out);
  if (kids.length) {
    const lone = ts.isArrowFunction(node) && node.parameters.length === 1 && ts.isIdentifier(node.parameters[0].name) && !node.parameters[0].type && !node.parameters[0].initializer && !node.parameters[0].dotDotDotToken && !node.type && !node.typeParameters;
    for (const k of kids) if (!(lone && (k.kind === ts.SyntaxKind.OpenParenToken || k.kind === ts.SyntaxKind.CloseParenToken))) tokens(k, sf, out);
    return out;
  }
  if (DROPPED.has(node.kind) || node.kind === ts.SyntaxKind.SyntaxList) return out;
  if (CLOSERS.has(node.kind) && out.at(-1)?.t === ",") out.pop();
  if (ts.isIdentifier(node)) out.push({ id: node.text });
  else if (node.kind === ts.SyntaxKind.JsxText) { const t = node.text.replace(/\s+/g, " ").trim(); if (t) out.push({ t: `x:${t}` }); }
  else if (ts.isStringLiteral(node) || node.kind === ts.SyntaxKind.NoSubstitutionTemplateLiteral) out.push({ t: `s:${node.text}` });
  else out.push({ t: node.getText(sf) });
  return out;
}

const key = (toks) => toks.map((x) => x.id ?? x.t).join(" ");

/** The file as tokens, its import statements sorted (and the names inside each). */
function fileTokens(path, text) {
  const sf = parse(path, text);
  if (sf.parseDiagnostics?.length) return null;
  const imports = [], rest = [];
  for (const s of sf.statements) {
    if (!ts.isImportDeclaration(s)) { tokens(s, sf, rest); rest.push({ t: "\n" }); continue; }
    const toks = tokens(s, sf);
    const open = toks.findIndex((x) => x.t === "{"), close = toks.findIndex((x) => x.t === "}");
    if (open >= 0) {
      const names = toks.slice(open + 1, close).reduce((all, x) => (x.t === "," ? all.push([]) : all.at(-1).push(x), all), [[]]);
      names.sort((a, b) => (key(a) < key(b) ? -1 : 1));
      toks.splice(open + 1, close - open - 1, ...names.flatMap((n, i) => (i ? [{ t: "," }, ...n] : n)));
    }
    imports.push(toks);
  }
  imports.sort((a, b) => (key(a) < key(b) ? -1 : 1));
  return [...imports.flatMap((i) => [...i, { t: "\n" }]), ...rest];
}

/** Names the file itself gives: variables, parameters, functions, classes, methods and types, not
 *  imports and not the keys of objects. */
function boundNames(path, text) {
  const out = new Set();
  const visit = (node) => {
    const gives = ts.isVariableDeclaration(node) || ts.isParameter(node) || ts.isBindingElement(node) || ts.isFunctionLike(node) || ts.isClassLike(node) || ts.isInterfaceDeclaration(node) || ts.isTypeAliasDeclaration(node) || ts.isEnumDeclaration(node) || ts.isTypeParameterDeclaration(node);
    if (gives && node.name && ts.isIdentifier(node.name) && !(ts.isBindingElement(node) && !node.propertyName)) out.add(node.name.text);
    ts.forEachChild(node, visit);
  };
  visit(parse(path, text));
  return out;
}

/** { cosmetic, renamed, foreign } of two texts of a JS or TS file, null when one does not parse.
 *  `foreign`: the renamed names this file does not give itself, so that only another file of the
 *  pull request can make them a rename and not a different call. */
export function jsCompare(path, before, after) {
  const a = fileTokens(path, before), b = fileTokens(path, after);
  if (!a || !b) return null;
  const there = new Map(), back = new Map();
  const same = a.length === b.length && a.every((x, i) => {
    const y = b[i];
    if (x.id === undefined || y.id === undefined) return x.t !== undefined && x.t === y.t;
    if (!there.has(x.id)) there.set(x.id, y.id);
    if (!back.has(y.id)) back.set(y.id, x.id);
    return there.get(x.id) === y.id && back.get(y.id) === x.id;
  });
  const renamed = same ? [...there].filter(([k, v]) => k !== v) : [];
  const [old, now] = renamed.length ? [boundNames(path, before), boundNames(path, after)] : [];
  return { cosmetic: same, renamed, foreign: renamed.filter(([k, v]) => !old.has(k) || !now.has(v)) };
}

/** Facts of Python files and comparisons of Python pairs, in one call of s3_pyfacts.py. */
function python(facts, compare) {
  if (!Object.keys(facts).length && !compare.length) return { facts: {}, compare: {} };
  const r = spawnSync("python3", ["-I", join(import.meta.dirname, "s3_pyfacts.py")], { input: JSON.stringify({ facts, compare }), encoding: "utf8", maxBuffer: 1 << 30, timeout: 300_000 });
  if (r.status !== 0) throw new Error(`s3_pyfacts.py: exit ${r.status}: ${(r.stderr ?? "").trim().split("\n").at(-1)}`);
  return JSON.parse(r.stdout);
}

function allFacts(texts) {
  const out = new Map(), py = {};
  for (const [path, text] of texts) if (PY.test(path)) py[path] = text; else if (JS.test(path)) out.set(path, jsFacts(path, text));
  for (const [path, f] of Object.entries(python(py, []).facts)) if (f) out.set(path, f);
  return out;
}

// ---- the repository at the graded commit ----

class Repo {
  constructor({ dir, tracked }) {
    this.dir = dir;
    this.files = new Set(tracked);
    this.texts = new Map();
    this.paths = tracked.filter((p) => !NOT_TEXT.test(p));
  }
  text(path) {
    if (!this.texts.has(path)) {
      const full = join(this.dir, path);
      let text = "";
      if (existsSync(full) && statSync(full).isFile() && statSync(full).size <= MAX_TEXT) text = readFileSync(full, "utf8");
      this.texts.set(path, text.includes("\0") ? "" : text);
    }
    return this.texts.get(path);
  }
  /** path → the names of `names` its text holds as whole words. */
  mentions(names) {
    const out = new Map();
    if (!names.length) return out;
    const re = new RegExp(`(?<![\\w$])(?:${names.map((n) => n.replace(/[$]/g, "\\$&")).join("|")})(?![\\w$])`, "g");
    for (const path of this.paths) {
      const found = new Set(this.text(path).match(re) ?? []);
      if (found.size) out.set(path, found);
    }
    return out;
  }
}

// ---- line hunks of one file, as the words that were taken out and put in ----

const WORD = /[A-Za-z_$][\w$]*|\d[\w.]*|"(?:[^"\\\n]|\\.)*"|'(?:[^'\\\n]|\\.)*'|\S/g;

/** Longest common subsequence as matched index pairs; texts over the cap are compared by their ends only. */
function matches(a, b) {
  let s = 0, e = 0;
  while (s < a.length && s < b.length && a[s] === b[s]) s++;
  while (e < a.length - s && e < b.length - s && a[a.length - 1 - e] === b[b.length - 1 - e]) e++;
  const pairs = Array.from({ length: s }, (_, i) => [i, i]);
  const A = a.slice(s, a.length - e), B = b.slice(s, b.length - e);
  if (A.length * B.length <= 4e6) {
    const w = B.length + 1, t = new Uint16Array((A.length + 1) * w);
    for (let i = A.length - 1; i >= 0; i--) for (let j = B.length - 1; j >= 0; j--) t[i * w + j] = A[i] === B[j] ? t[(i + 1) * w + j + 1] + 1 : Math.max(t[(i + 1) * w + j], t[i * w + j + 1]);
    for (let i = 0, j = 0; i < A.length && j < B.length;) {
      if (A[i] === B[j]) pairs.push([s + i++, s + j++]);
      else if (t[(i + 1) * w + j] >= t[i * w + j + 1]) i++;
      else j++;
    }
  }
  for (let i = e; i > 0; i--) pairs.push([a.length - i, b.length - i]);
  return pairs;
}

const gaps = (a, b) => {
  const out = [];
  let i = 0, j = 0;
  for (const [x, y] of [...matches(a, b), [a.length, b.length]]) {
    if (x > i || y > j) out.push([i, x, j, y]);
    i = x + 1; j = y + 1;
  }
  return out;
};

const NAME = /^[A-Za-z_$][\w$]*$/;

/** Names put in the place of others: [{ old, now, line }] (line in the new text). A pair counts when
 *  both names stand at the same place of a changed piece of code, as a call, a new, a JSX tag, an
 *  import or a value, and what follows them is the same kind of thing. */
export function replacements(before, after) {
  const a = before.split("\n"), b = after.split("\n");
  const out = [];
  for (const [a0, a1, b0, b1] of gaps(a, b)) {
    if (a1 === a0 || b1 === b0) continue;
    const A = a.slice(a0, a1).join("\n").match(WORD) ?? [];
    const B = [], lines = [];
    for (let l = b0; l < b1; l++) for (const w of b[l].match(WORD) ?? []) { B.push(w); lines.push(l + 1); }
    for (const [x0, x1, y0, y1] of gaps(A, B)) {
      if (x1 - x0 !== y1 - y0 && !(x1 > x0 && y1 > y0)) continue;
      for (const i of [...Array(x1 - x0).keys()]) {
        const old = A[x0 + i], now = B[y0 + i];
        if (y0 + i >= y1 || !NAME.test(old) || !NAME.test(now ?? "") || old === now) continue;
        const calls = [A[x0 + i + 1] === "(", B[y0 + i + 1] === "("];
        if (calls[0] !== calls[1]) continue;
        out.push({ old, now, line: lines[y0 + i] });
      }
    }
  }
  return out;
}

// ---- U1 ----

/** The file an import names, for both languages; null when it is a package or an alias. */
function resolved(path, imp, files) {
  if (JS.test(path)) return resolveJs(path, imp.from, files);
  const dots = imp.from ? imp.from.split(".") : [];
  const roots = imp.level ? [posix.join(posix.dirname(path), "../".repeat(imp.level - 1))] : [".", "src", posix.dirname(path), ...posix.dirname(path).split("/").map((_, i, all) => all.slice(0, i + 1).join("/"))];
  for (const root of roots) {
    const stem = posix.join(root, ...dots);
    for (const c of [`${stem}.py`, `${stem}/__init__.py`]) if (files.has(c)) return c;
  }
  return null;
}

/** The lines where `path` uses or imports `name` of `home`: straight, through one index file, or, when the import
 *  cannot be resolved (an alias or a workspace package), because the repository declares it once. */
function usesFrom(path, facts, name, home, repo, unique) {
  const lines = [];
  for (const imp of facts.imports) {
    if (imp.name !== name) continue;
    const target = resolved(path, imp, repo.files);
    const through = target && target !== home && /(^|\/)(index\.[cm]?[jt]sx?|__init__\.py)$/.test(target);
    const outside = !target && !imp.from.startsWith(".") && !imp.level && unique;
    if (target === home || (through && unique) || outside) lines.push(...facts.uses.filter(([n]) => n === imp.local).map(([, l]) => l), imp.line);
  }
  return lines;
}

function oldStillUsed({ repo, changes, before, isSource, isTest }) {
  const touched = new Set(changes.flatMap((c) => [c.path, c.old].filter(Boolean)));
  const sources = changes.filter((c) => isSource(c.path) && c.status !== "D");
  const now = allFacts(sources.map((c) => [c.path, repo.text(c.path)]));
  const was = allFacts([...before].filter(([p]) => isSource(p)));
  const oldNames = new Set([...was.values()].flatMap((f) => f.decls.map((d) => d.name)));
  const added = new Map();
  for (const [path, f] of now) for (const d of f.decls) if (!oldNames.has(d.name) && (d.kind === "function" || d.kind === "class" || (d.kind === "const" && d.exported))) added.set(d.name, { path, ...d });
  if (!added.size) return [];
  const swaps = new Map();
  for (const c of sources) {
    if (c.status === "A" || !now.has(c.path) || !was.has(c.old ?? c.path)) continue;
    const usedNow = new Set([...now.get(c.path).uses.map(([n]) => n.replace(/^\./, ""))]);
    const usedWas = new Set([...was.get(c.old ?? c.path).uses.map(([n]) => n.replace(/^\./, ""))]);
    for (const r of replacements(before.get(c.old ?? c.path), repo.text(c.path))) {
      if (!added.has(r.now) || added.has(r.old) || !usedWas.has(r.old) || !usedNow.has(r.now)) continue;
      const s = swaps.get(r.old) ?? { now: r.now, places: [] };
      if (s.now === r.now) s.places.push({ path: c.path, from: c.old ?? c.path, line: r.line });
      swaps.set(r.old, s);
    }
  }
  if (!swaps.size) return [];
  const mentions = repo.mentions([...swaps.keys()]);
  const files = allFacts([...mentions.keys()].filter((p) => JS.test(p) || PY.test(p)).map((p) => [p, repo.text(p)]));
  const found = [];
  for (const [old, s] of swaps) {
    const homes = [...files].filter(([p, f]) => isSource(p) && f.decls.some((d) => d.name === old && d.kind !== "type")).map(([p]) => p);
    const rest = [];
    for (const home of homes.filter((h) => related(s, old, h, was, repo, homes.length === 1))) for (const [path, f] of files) {
      if (touched.has(path) || path === home || isTest(path) || !isSource(path)) continue;
      const lines = usesFrom(path, f, old, home, repo, homes.length === 1);
      if (lines.length) rest.push({ path, line: lines[0], home });
    }
    if (!rest.length) continue;
    const home = rest[0].home;
    const y = added.get(s.now);
    found.push({ rule: "U1", path: rest[0].path, line: rest[0].line, old, now: s.now, home, new_path: y.path, new_line: y.line, switched: s.places, remaining: rest });
  }
  return found;
}

/** Whether a file that made the switch took the old name from `home` before it. */
function related(swap, old, home, was, repo, unique) {
  return swap.places.some(({ path, from }) => {
    const f = was.get(from);
    return path === home || (!!f && usesFrom(from, f, old, home, repo, unique).length > 0);
  });
}

// ---- U2 ----

/** Files and names a framework or a tool finds by convention. Part of the freeze. */
export const CONVENTION_FILE = /(^|\/)(page|layout|route|loading|error|not-found|template|default|middleware|instrumentation|global-error|sitemap|robots|manifest|opengraph-image|icon|head|_app|_document|\+[\w.-]+|root|entry\.(client|server)|conftest|setup|manage|wsgi|asgi|settings|urls|admin|apps|models|signals|tasks|celery|__main__|noxfile|fabfile|gunicorn\.conf)\.(?:[cm]?[jt]sx?|py)$|\.(config|conf|stories|story|workflow|setup|d|generated|gen)\.[cm]?[jt]sx?$|(^|\/)(pages|app\/api|api|routes|commands|management|migrations|alembic|versions|plugins|examples?|demos?|docs?|scripts|templates|fixtures|benchmarks?|playground|generated|__generated__|stories|skills|hooks\/scripts)\//;
export const CONVENTION_NAME = /^(main|app|application|setup|teardown|handler|lambda_handler|default|config|metadata|viewport|runtime|dynamic|revalidate|maxDuration|preferredRegion|generate[A-Z]\w*|get(Server|Static)(Side)?(Props|Paths)|loader|action|links|meta|headers|GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS|register|activate|deactivate|up|down|upgrade|downgrade|load|run|handle\w*Error|urlpatterns|logger|log|__\w+__)$/;
const INDEX = /(^|\/)(index\.[cm]?[jt]sx?|__init__\.py|mod\.ts)$/;

const strings = (v) => (typeof v === "string" ? [v] : v && typeof v === "object" ? Object.values(v).flatMap(strings) : []);

/** The source files that are the public door of a package: what package.json names, and index files
 *  beside a package.json or in its src. Built files are read back to src. */
function entryFiles(repo) {
  const out = new Set();
  for (const manifest of repo.paths.filter((p) => /(^|\/)package\.json$/.test(p))) {
    let pkg;
    try { pkg = JSON.parse(repo.text(manifest)); } catch { continue; }
    const root = posix.dirname(manifest);
    const named = strings([pkg.main, pkg.module, pkg.types, pkg.typings, pkg.browser, pkg.bin, pkg.exports]);
    const usual = pkg.private && !named.length ? [] : ["index", "src/index", "src/main", "lib/index"];
    for (const n of [...named, ...usual]) {
      const stem = posix.normalize(n).replace(/^\.\//, "").replace(/\.d\.[cm]?ts$|\.[cm]?[jt]sx?$/, "");
      for (const s of [stem, stem.replace(/^(dist|build|lib|out)\/((esm|cjs|es|types|src)\/)?/, "src/")]) {
        for (const e of ["", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".mts", ".cjs"]) if (repo.files.has(posix.join(root, s + e))) out.add(posix.join(root, s + e));
      }
    }
  }
  return out;
}

/** The files whose every export leaves a package: the doors, and what they pass on with `export *`.
 *  In Python every `__init__.py` is a door for what it passes on with `from .x import *`. */
function openFiles(repo) {
  const open = new Set(), queue = [...entryFiles(repo)].filter((p) => JS.test(p));
  for (const p of repo.paths) if (/(^|\/)__init__\.py$/.test(p) && /import\s*\*/.test(repo.text(p))) queue.push(p);
  while (queue.length) {
    const path = queue.pop();
    if (open.has(path)) continue;
    open.add(path);
    const f = allFacts([[path, repo.text(path)]]).get(path);
    if (!f) continue;
    const stars = [...f.reexports.filter((r) => r.name === "*" && r.from).map((r) => ({ from: r.from })), ...(PY.test(path) ? f.imports.filter((i) => i.name === "*" && i.level) : [])];
    for (const s of stars) { const t = resolved(path, s, repo.files); if (t) queue.push(t); }
  }
  return open;
}

function newExportUnused({ repo, changes, before, isSource, isTest }) {
  const sources = changes.filter((c) => isSource(c.path) && c.status !== "D" && !isTest(c.path) && !CONVENTION_FILE.test(c.path) && !INDEX.test(c.path));
  if (!sources.length) return [];
  const now = allFacts(sources.map((c) => [c.path, repo.text(c.path)]));
  const oldNames = new Set([...allFacts([...before].filter(([p]) => JS.test(p) || PY.test(p))).values()].flatMap((f) => f.decls.map((d) => d.name)));
  const fresh = [];
  for (const [path, f] of now) for (const d of f.decls) {
    if (d.exported && !d.isDefault && !d.decorated && !oldNames.has(d.name) && !CONVENTION_NAME.test(d.name) && !f.listed.includes(d.name)) fresh.push({ path, ...d });
  }
  if (!fresh.length) return [];
  const open = openFiles(repo);
  const left = fresh.filter((d) => !open.has(d.path));
  const mentions = repo.mentions([...new Set(left.map((d) => d.name))]);
  return left.filter((d) => {
    if ([...mentions].some(([p, names]) => p !== d.path && names.has(d.name))) return false;
    // In its own file a list of exports, a comment and the definition itself are not uses.
    return !now.get(d.path).uses.some(([n, l]) => n.replace(/^\./, "") === d.name && (l < d.start || l > d.end));
  }).map((d) => ({ rule: "U2", path: d.path, line: d.line, name: d.name, kind: d.kind, start: d.start, end: d.end }));
}

// ---- M ----

/** Comments a tool obeys: adding one belongs to the work on that tool, so it is not a cosmetic edit. */
const DIRECTIVE = /eslint-|@ts-|prettier-ignore|biome-ignore|istanbul|c8 ignore|webpackChunkName|@vite-|noqa|type:\s*ignore|pylint:|pyright:|mypy:|pragma:|fmt:\s*(?:on|off|skip)|ruff:|isort:|["']use (?:client|server|strict)["']/;
const directives = (text) => text.split("\n").filter((l) => DIRECTIVE.test(l)).map((l) => l.trim()).sort().join("\n");

const countOf = (text, name) => text.split(new RegExp(`(?<![\\w$])${name.replace(/[$]/g, "\\$&")}(?![\\w$])`)).length - 1;

function mixedPurpose({ repo, changes, before, isSource }) {
  const sources = changes.filter((c) => isSource(c.path) && c.status !== "D");
  const pairs = sources.filter((c) => c.status !== "A" && before.has(c.old ?? c.path)).map((c) => ({ ...c, a: before.get(c.old ?? c.path), b: repo.text(c.path) })).filter((c) => c.a !== c.b);
  const py = python({}, pairs.filter((c) => PY.test(c.path)).map((c) => [c.path, c.a, c.b])).compare;
  const compared = pairs.map((c) => ({ ...c, r: PY.test(c.path) ? py[c.path] : JS.test(c.path) ? jsCompare(c.path, c.a, c.b) : null })).filter((c) => c.r);
  const topNames = (texts) => new Set([...allFacts(texts).values()].flatMap((f) => f.decls.map((d) => d.name)));
  const was = topNames(sources.filter((c) => before.has(c.old ?? c.path)).map((c) => [c.old ?? c.path, before.get(c.old ?? c.path)]));
  const now = topNames(sources.map((c) => [c.path, repo.text(c.path)]));
  const renamedHere = ([o, n]) => was.has(o) && !now.has(o) && now.has(n) && !was.has(n);
  const form = compared.filter((c) => c.r.cosmetic && c.r.foreign.every(renamedHere));
  const behaviour = [...compared.filter((c) => !form.includes(c)).map((c) => c.path), ...sources.filter((c) => c.status === "A").map((c) => c.path)];
  // A new name that a file with a change in behaviour takes up too is part of that change.
  const gains = (name) => behaviour.some((p) => { const c = pairs.find((x) => x.path === p); return countOf(repo.text(p), name) > (c ? countOf(c.a, name) : 0); });
  const cosmetic = form.filter((c) => directives(c.a) === directives(c.b) && !c.r.renamed.some(([, n]) => gains(n)));
  if (!behaviour.length || cosmetic.length < MIXED_FILES || cosmetic.length / sources.length < MIXED_SHARE) return [];
  const size = (c) => Math.abs(c.a.length - c.b.length);
  const first = [...cosmetic].sort((x, y) => size(y) - size(x) || (x.path < y.path ? -1 : 1))[0];
  return [{ rule: "M", path: first.path, line: 1, cosmetic: cosmetic.map((c) => c.path), behaviour, renames: cosmetic.filter((c) => c.r.renamed.length).length }];
}

export function runChecks({ dir, tracked, changes, before, isSource, isTest }) {
  const given = { repo: new Repo({ dir, tracked }), changes, before, isSource, isTest };
  return [...oldStillUsed(given), ...newExportUnused(given), ...mixedPurpose(given)];
}
