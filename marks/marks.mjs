// @ts-check
// Mark tracker for TypeScript and JavaScript (stage 0 of the 12-18 plan).
//
// A "mark" is one finding of the six deterministic rules MergeGrade's rubric already uses
// (function over 60 lines, cognitive complexity over 15, nesting over 4, explicit `any`,
// file over 400 lines, unused variable or import). This file is the extractor for script
// files: marksOf(text, path) gives the marks of one file version, each tied to a function by
// its qualified name, plus every function's lines and body hash. What a change introduced and
// what became of it later is decided in marks.py, the same way for every language.
//
// The rules and thresholds are not copied here: they are imported from a checkout of the
// analyzer (ANALYZER_DIR, default /home/user/mergegrade-analyzer), so a mark means exactly
// what the product reports. Nothing here reads a repository or the network.
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { tmpdir } from "node:os";
import { createInterface } from "node:readline";
import { extname, join } from "node:path";
import { pathToFileURL } from "node:url";

export const ANALYZER_DIR = process.env.ANALYZER_DIR ?? "/home/user/mergegrade-analyzer";
export const FILE_SCOPE = "<file>";
export const TOP_SCOPE = "<top>";
const UNUSED = "@typescript-eslint/no-unused-vars";
const WHOLE_FILE = "max-lines";
const FUNCTIONS = new Set(["FunctionDeclaration", "FunctionExpression", "ArrowFunctionExpression"]);
const CLASSES = new Set(["ClassDeclaration", "ClassExpression"]);
const MEMBERS = new Set(["MethodDefinition", "Property", "PropertyDefinition", "TSAbstractMethodDefinition"]);
const SUFFIXES = new Set([".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"]);

/** @typedef {{ name: string, local: string, start: number, end: number, startColumn: number, endColumn: number, hash: string }} FunctionSpan */
/** @typedef {{ rule: string, fn: string, detail: string, line: number, endLine: number }} Mark */
/** @typedef {{ parseError: boolean, functions: FunctionSpan[], marks: Mark[] }} FileMarks */

export const supports = (/** @type {string} */ path) => SUFFIXES.has(extname(path));

/** The node whose source range stands for the function: the member or declaration holding it. */
function owner(node) {
  const p = node.parent;
  if (!p) return node;
  if (MEMBERS.has(p.type) && p.value === node) return p;
  if (p.type === "VariableDeclarator" && p.init === node) return p;
  if (p.type === "AssignmentExpression" && p.right === node) return p;
  return node;
}

function keyName(key, computed, source) {
  if (computed) return `[${source.getText(key)}]`;
  if (key.type === "Identifier") return key.name;
  if (key.type === "PrivateIdentifier") return `#${key.name}`;
  return key.type === "Literal" ? String(key.value) : source.getText(key);
}

/** The name the code itself gives a function or class, or null for an anonymous one. */
function ownName(node, source) {
  if (node.id?.name) return node.id.name;
  const p = node.parent;
  if (!p) return null;
  if (MEMBERS.has(p.type) && p.value === node) {
    const prefix = p.kind === "get" || p.kind === "set" ? `${p.kind} ` : "";
    return prefix + keyName(p.key, p.computed, source);
  }
  if (p.type === "VariableDeclarator" && p.init === node && p.id.type === "Identifier") return p.id.name;
  if (p.type === "AssignmentExpression" && p.right === node) return source.getText(p.left).replace(/\s+/g, "");
  return null;
}

/**
 * A stable name for a callback that has none: the call it is passed to and that call's first
 * plain string, as in test("retries once"). Counting anonymous functions alone would rename
 * every later test when one is inserted. Without a string the caller numbers it per callee.
 */
function callName(node, source) {
  const p = node.parent;
  if (p?.type !== "CallExpression" || !p.arguments.includes(node)) return null;
  const callee = source.getText(p.callee).replace(/\s+/g, "").slice(0, 40);
  const title = p.arguments.find((a) => (a.type === "Literal" && typeof a.value === "string") || (a.type === "TemplateLiteral" && a.expressions.length === 0));
  if (!title) return { base: `${callee}()` };
  const text = title.type === "Literal" ? title.value : title.quasis[0].value.cooked;
  return { name: `${callee}(${JSON.stringify(String(text).slice(0, 60))})` };
}

/** Names of what encloses a node, outermost first: functions, classes and named object literals. */
function scopeOf(node, names, source) {
  const parts = [];
  for (let a = node.parent; a; a = a.parent) {
    if (FUNCTIONS.has(a.type)) parts.push(names.get(a) ?? "<fn>");
    else if (CLASSES.has(a.type)) parts.push(ownName(a, source) ?? "<class>");
    else if (a.type === "ObjectExpression") {
      const name = ownName(a, source);
      if (name) parts.push(name);
    }
  }
  return parts.reverse();
}

/** Parameters and body with all whitespace removed: equal for a function that only moved or was renamed. */
function bodyHash(node, source) {
  const from = node.params[0]?.range[0] ?? node.body.range[0];
  const text = source.text.slice(from, node.range[1]).replace(/\s+/g, "");
  return createHash("sha1").update(text).digest("hex").slice(0, 12);
}

/**
 * A rule that reports every function once, as JSON: qualified name, lines and body hash.
 * A callback is named after its call (callName); other anonymous functions are numbered in
 * source order inside their enclosing scope.
 */
const functionsRule = {
  meta: { type: "suggestion", schema: [], messages: { fn: "{{json}}" } },
  create(context) {
    const source = context.sourceCode;
    const names = new WeakMap();
    const anonymous = new Map();
    const enter = (node) => {
      const scope = scopeOf(node, names, source);
      const call = callName(node, source);
      let local = ownName(node, source) ?? call?.name;
      if (!local) {
        const base = call?.base ?? "<fn>";
        const at = `${scope.join(".")}\u0001${base}`;
        anonymous.set(at, (anonymous.get(at) ?? 0) + 1);
        local = `${base}#${anonymous.get(at)}`;
      }
      names.set(node, local);
      const loc = owner(node).loc;
      const span = { name: [...scope, local].join("."), local, start: loc.start.line, end: loc.end.line, startColumn: loc.start.column + 1, endColumn: loc.end.column + 1, hash: bodyHash(node, source) };
      context.report({ node, messageId: "fn", data: { json: JSON.stringify(span) } });
    };
    return { FunctionDeclaration: enter, FunctionExpression: enter, ArrowFunctionExpression: enter };
  },
};

let linter;
/** ESLint rule id -> the product's name for that count (longFunctions, explicitAny, ...). */
let ruleNames = {};
/** One ESLint for the process: the analyzer's rubric config plus the function-reporting rule. */
async function getLinter() {
  if (linter) return linter;
  const require = createRequire(join(ANALYZER_DIR, "package.json"));
  const { ESLint } = require("eslint");
  const { rubricConfig, RULE_KEYS } = await import(pathToFileURL(join(ANALYZER_DIR, "src/eslint-config.mjs")).href);
  ruleNames = RULE_KEYS;
  const extra = { files: ["**/*.{ts,tsx,js,jsx,mjs,cjs}"], plugins: { marks: { rules: { functions: functionsRule } } }, rules: { "marks/functions": "error" } };
  linter = new ESLint({ cwd: tmpdir(), overrideConfigFile: true, overrideConfig: [...rubricConfig(new Map()), extra] });
  return linter;
}

const inside = (/** @type {FunctionSpan} */ f, line, column) =>
  (line > f.start || (line === f.start && column >= f.startColumn)) && (line < f.end || (line === f.end && column <= f.endColumn));

/** The innermost function holding a position, or the top-level scope. */
function functionAt(functions, line, column) {
  let best = null;
  for (const f of functions) {
    if (!inside(f, line, column)) continue;
    if (!best || f.start > best.start || (f.start === best.start && f.startColumn >= best.startColumn)) best = f;
  }
  return best ? best.name : TOP_SCOPE;
}

function toMark(message, functions) {
  const rule = ruleNames[message.ruleId];
  const endLine = message.endLine ?? message.line;
  if (message.ruleId === WHOLE_FILE) return { rule, fn: FILE_SCOPE, detail: "", line: 1, endLine: 1 };
  const detail = message.ruleId === UNUSED ? (/'([^']+)'/.exec(message.message)?.[1] ?? "") : "";
  return { rule, fn: functionAt(functions, message.line, message.column), detail, line: message.line, endLine };
}

/**
 * The marks of one file version. The path is used only for its extension (which decides
 * whether JSX is read), so no ignore rule of ESLint can depend on where the file lived.
 * @param {string} text
 * @param {string} path
 * @returns {Promise<FileMarks>}
 */
export async function marksOf(text, path) {
  const eslint = await getLinter();
  const [result] = await eslint.lintText(text, { filePath: join(tmpdir(), `file${extname(path)}`) });
  const messages = result?.messages ?? [];
  if (messages.some((m) => m.fatal)) return { parseError: true, functions: [], marks: [] };
  const functions = messages.filter((m) => m.ruleId === "marks/functions").map((m) => JSON.parse(m.message));
  const marks = messages.filter((m) => m.ruleId in ruleNames).map((m) => toMark(m, functions));
  return { parseError: false, functions, marks };
}

/** One request of batch mode: a file on disk and the path it had in its repository. */
async function answer(line) {
  const { id, file, path } = JSON.parse(line);
  if (!supports(path)) return { id, unsupported: true };
  return { id, ...(await marksOf(readFileSync(file, "utf8"), path)) };
}

/**
 * Command line. `node marks.mjs <file> [path it had]` prints one file's marks as JSON.
 * `node marks.mjs --batch` answers one JSON line per request line on stdin
 * ({"id", "file", "path"}), in order, so a caller can keep one process for many files.
 */
async function main([first, name]) {
  if (!first) throw new Error("usage: node marks.mjs <file> [original path] | --batch");
  if (first !== "--batch") {
    process.stdout.write(`${JSON.stringify(await marksOf(readFileSync(first, "utf8"), name ?? first))}\n`);
    return;
  }
  for await (const line of createInterface({ input: process.stdin })) {
    if (line.trim()) process.stdout.write(`${JSON.stringify(await answer(line))}\n`);
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  main(process.argv.slice(2)).catch((error) => {
    process.stderr.write(`${error.message}\n`);
    process.exitCode = 1;
  });
}
