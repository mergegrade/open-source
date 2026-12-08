// G2, injected defects (PREREGISTRATION.md, "G2 and G3"), pure logic: where on a pull request's
// added lines each of the ten preregistered operators applies, and what the line becomes.
// 9-g2-build.mjs does the I/O, the syntax checks and the draw.

export const OPERATORS = {
  boundary: "boundary comparison changed (< and <=, > and >=)",
  negate: "condition negated",
  boolean: "boolean operator swapped (&& and ||, and and or)",
  guard: "null/undefined/None guard removed",
  swapArgs: "two call arguments swapped",
  wrongVar: "a variable replaced by another in-scope variable",
  await: "await removed from a call whose result is used",
  offByOne: "index or slice bound off by one",
  constant: "constant changed (0 and 1, true and false)",
  swallow: "thrown error replaced by a silent return",
};

const SKIP_JS = /^\s*(import\b|export\s+(\*|\{[^}]*\})\s+from\b|\/\/|\/\*|\*|@|type\s+\w|interface\s|declare\s)|\bconsole\.|\blog(ger)?\.\w+\(/;
const SKIP_PY = /^\s*(import\b|from\s+\S+\s+import\b|#|@)|\bprint\(|\blog(ger|ging)?\.\w+\(|"""|'''/;
const KEYWORDS = new Set("if else for while do return function const let var new this true false null undefined typeof instanceof in of class extends super await async yield try catch finally throw switch case break continue default delete void import export from as and or not is None True False def lambda pass raise with elif except self cls print len str int float list dict set tuple range".split(" "));

/** The line with string literals and comments blanked out (same length), so operators only see code. */
export function maskCode(line, lang) {
  const out = [...line];
  let quote = null;
  for (let i = 0; i < line.length; i++) {
    const c = line[i];
    if (quote) {
      out[i] = "\x01";
      if (c === "\\") {
        if (i + 1 < line.length) out[++i] = "\x01";
      } else if (c === quote) quote = null;
      continue;
    }
    if (c === '"' || c === "'" || (lang === "js" && c === "`")) {
      quote = c;
      out[i] = "\x01";
    } else if ((lang === "js" && c === "/" && line[i + 1] === "/") || (lang === "py" && c === "#")) {
      for (let j = i; j < line.length; j++) out[j] = "\x01";
      break;
    }
  }
  return out.join("");
}

const balanced = (s) => {
  let d = 0;
  for (const c of s) {
    if (c === "(") d++;
    else if (c === ")" && --d < 0) return false;
  }
  return d === 0;
};

/** Every match of `re` on the masked line, applied to the original line through `edit`. */
function eachMatch(masked, line, re, edit) {
  const out = [];
  for (const m of masked.matchAll(re)) {
    const replacement = edit(m);
    if (replacement === null || replacement === undefined) continue;
    out.push(line.slice(0, m.index) + replacement + line.slice(m.index + m[0].length));
  }
  return out.filter((t) => t !== line);
}

const BOUNDARY = { "<": "<=", "<=": "<", ">": ">=", ">=": ">" };

// Negation the way a person would get it wrong, never a double negation (judged implausible):
// drop a leading "!"/"not", flip a single (in)equality, or else wrap the whole condition.
const SIMPLE_JS = /^![\w$.?()[\]]+$/;
function negateJs(cond, masked) {
  const t = masked.trim();
  if (SIMPLE_JS.test(t) && !t.startsWith("!(")) return cond.replace(/^(\s*)!/, "$1");
  if (!/&&|\|\||\?/.test(t) && (t.match(/[!=]==?/g) ?? []).length === 1) {
    return cond.replace(/(!==?|===?)/, (op) => ({ "===": "!==", "!==": "===", "==": "!=", "!=": "==" })[op]);
  }
  if (t.startsWith("!")) return null;
  return `!(${cond})`;
}
function negatePy(cond, masked) {
  const t = masked.trim();
  if (/^not\s+[\w.()[\]]+$/.test(t)) return cond.replace(/^(\s*)not\s+/, "$1");
  if (!/\b(and|or)\b/.test(t)) {
    if (/ is not /.test(t)) return cond.replace(/ is not /, " is ");
    if (/ not in /.test(t)) return cond.replace(/ not in /, " in ");
    if (/ is /.test(t)) return cond.replace(/ is /, " is not ");
    if ((t.match(/==|!=/g) ?? []).length === 1) return cond.replace(/==|!=/, (op) => (op === "==" ? "!=" : "=="));
  }
  if (/^not\b/.test(t)) return null;
  return `not (${cond})`;
}

/** Names that hold positions, the only ones an index can be off by one on. */
const INDEX_NAME = /^(i|j|k|n|m|idx|index|pos|position|offset|start|end|\w*(Index|Idx|_index|_idx|_pos|Pos))$/;

/** Names a hunk declares (const/let/var, function parameters, Python assignments and parameters). */
export function declaredNames(lines, lang) {
  const names = [];
  for (const raw of lines) {
    const t = maskCode(raw, lang);
    const decl = lang === "js" ? /\b(?:const|let|var)\s+([A-Za-z_$][\w$]*)/g : /^\s*([A-Za-z_]\w*)\s*(?::[^=]+)?=(?!=)/g;
    for (const m of t.matchAll(decl)) names.push(m[1]);
    const params = t.match(lang === "js" ? /\bfunction\s*[\w$]*\s*\(([^)]*)\)|\(([^()]*)\)\s*=>/ : /^\s*(?:async\s+)?def\s+\w+\s*\(([^)]*)\)/);
    if (params) {
      for (const p of (params[1] ?? params[2] ?? "").split(",")) {
        const name = p.trim().replace(/^\*{1,2}|^\.\.\./, "").match(/^[A-Za-z_$][\w$]*/)?.[0];
        if (name) names.push(name);
      }
    }
  }
  return [...new Set(names)].filter((n) => !KEYWORDS.has(n) && n.length >= 2);
}

/** The mutations of one added line: [{ op, text }] where text null deletes the line. `names` are
 *  the variables the pull request's added lines in this file declare (for wrongVar). */
export function lineMutations(line, lang, names = []) {
  if (!line.trim() || (lang === "js" ? SKIP_JS : SKIP_PY).test(line)) return [];
  const masked = maskCode(line, lang);
  const out = [];
  const add = (op, texts) => texts.forEach((text) => out.push({ op, text }));

  // Version tuples: (3, 15, 0, ...) > (3, 15) equals >=, so the change would be equivalent.
  if (!/version_info/.test(masked)) add("boundary", eachMatch(masked, line, / (<=|>=|<|>) /g, (m) => ` ${BOUNDARY[m[1]]} `));

  if (lang === "js") {
    const m = masked.match(/^(\s*(?:\}\s*else\s+)?(?:if|while)\s*\()(.*)(\)\s*\{?\s*)$/);
    if (m && balanced(m[2]) && m[2].trim()) {
      const cond = line.slice(m[1].length, m[1].length + m[2].length);
      const neg = negateJs(cond, m[2]);
      if (neg !== null) add("negate", [m[1] + neg + line.slice(m[1].length + m[2].length)]);
    }
  } else {
    const m = masked.match(/^(\s*(?:if|elif|while)\s+)(.+?)(:\s*)$/);
    if (m && m[2].trim()) {
      const cond = line.slice(m[1].length, m[1].length + m[2].length);
      const neg = negatePy(cond, m[2]);
      if (neg !== null) add("negate", [m[1] + neg + line.slice(m[1].length + m[2].length)]);
    }
  }

  add("boolean", lang === "js" ? eachMatch(masked, line, / (&&|\|\|) /g, (m) => (m[1] === "&&" ? " || " : " && ")) : eachMatch(masked, line, / (and|or) /g, (m) => (m[1] === "and" ? " or " : " and ")));

  if (lang === "js") {
    add("guard", eachMatch(masked, line, /\?\.(?=[\w$[(])/g, (m) => (/[[(]/.test(masked[m.index + 2]) ? "" : ".")));
    if (/^\s*if\s*\(\s*(!\s*[\w$.]+|[\w$.]+\s*[=!]==?\s*(null|undefined)|(null|undefined)\s*[=!]==?\s*[\w$.]+)\s*\)\s*(return|continue|throw)\b.*$/.test(masked)) add("guard", [null]);
    add("guard", eachMatch(masked, line, /\s*\?\?\s*[^,;)\]}]+/g, () => ""));
  } else if (/^\s*if\s+(not\s+[\w.]+|[\w.]+\s+is\s+None)\s*:\s*(return|continue|raise)\b.*$/.test(masked)) {
    add("guard", [null]);
  }

  add("swapArgs", eachMatch(masked, line, /([\w$.]+)\(\s*([A-Za-z_$][\w$.]*)\s*,\s*([A-Za-z_$][\w$.]*)\s*\)/g, (m) => {
    if (m[2] === m[3] || KEYWORDS.has(m[2]) || KEYWORDS.has(m[3]) || /^(if|while|for|switch|catch|function|def)$/.test(m[1])) return null;
    return `${m[1]}(${m[3]}, ${m[2]})`;
  }));

  const declaredHere = new Set(declaredNames([line], lang));
  for (const [i, a] of names.entries()) {
    if (declaredHere.has(a)) continue;
    const b = names[i - 1] ?? names[i + 1];
    if (!b || b === a) continue;
    const re = new RegExp(`(?<![\\w$.])${a.replace(/\$/g, "\\$")}(?![\\w$]|\\s*:(?!:))`, "g");
    add("wrongVar", eachMatch(masked, line, re, () => b));
  }

  add("await", eachMatch(masked, line, /(=|return|\(|,)(\s*)await\s+/g, (m) => m[1] + m[2]));

  add("offByOne", eachMatch(masked, line, /\[([A-Za-z_$][\w$]*)\]/g, (m) => (INDEX_NAME.test(m[1]) ? `[${m[1]} + 1]` : null)));
  add("offByOne", eachMatch(masked, line, /(\.length|len\([^()]*\)) - 1\b/g, (m) => m[1]));
  if (lang === "py") add("offByOne", eachMatch(masked, line, /\[:([A-Za-z_]\w*)\]/g, (m) => `[:${m[1]} - 1]`));

  // Not a signed literal: -1 becoming -0 was judged implausible.
  // Nor an arithmetic operand: "+ 1" becoming "+ 0" was judged implausible.
  add("constant", eachMatch(masked, line, /(?<![\w$.\-+]|[-+*/%]=?\s*)([01])(?![\w$.])/g, (m) => (m[1] === "0" ? "1" : "0")));
  add("constant", eachMatch(masked, line, lang === "js" ? /\b(true|false)\b/g : /\b(True|False)\b/g, (m) => ({ true: "false", false: "true", True: "False", False: "True" })[m[1]]));

  if (lang === "js") {
    const m = masked.match(/^(\s*)throw\b(.*?);?\s*$/);
    if (m && balanced(m[2])) add("swallow", [`${m[1]}return;`]);
  } else {
    const m = masked.match(/^(\s*)raise\b(.*)$/);
    if (m && balanced(m[2])) add("swallow", [`${m[1]}return None`]);
  }
  return out;
}

/** Every site of a pull request's file: [{ line, op, original, text }] over its added lines. */
export function fileSites(added, lang) {
  const names = declaredNames(added.map((a) => a.text), lang);
  return added.flatMap((a) => lineMutations(a.text, lang, names).map((m) => ({ line: a.line, op: m.op, original: a.text, text: m.text })));
}

/** A seeded shuffle (Fisher–Yates) with a random() in [0, 1). */
export function shuffle(items, random) {
  const a = [...items];
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(random() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}

/** The order in which a pull request's sites are tried: uniform over all (line, operator) sites,
 *  as preregistered; the builder skips operators that reached their 20% share. */
export const siteOrder = (sites, random) => shuffle(sites, random);

/** At most `cap` items per key, keeping the first ones in the given order. */
export function capPer(items, key, cap) {
  const seen = new Map();
  return items.filter((item) => {
    const k = key(item);
    seen.set(k, (seen.get(k) ?? 0) + 1);
    return seen.get(k) <= cap;
  });
}

// Amendment 1 to G2 (2026-12-07, after the first 40-mutant check: 28/40 valid). A second reader
// judged these site patterns invalid; each check below removes one of them. `lines` is the file
// at the merge, `site.line` is 1-based.

/** Generated files: a header marker in the first 40 lines, or a generated path. */
export const isGeneratedFile = (path, text) =>
  /_pb2\.py$|(^|\/)(generated|__generated__)\//.test(path) ||
  /automatically generated|auto-generated|autogenerated|do not edit|generated by/i.test(text.split("\n").slice(0, 40).join("\n"));

const near = (lines, from, count) => lines.slice(Math.max(0, from), Math.max(0, from) + count).join("\n");
const escape = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

/** The leading operand of a truthiness or null check ("x", "this.x", "x is not None", "x !== null",
 *  "x and ..."), or null when the condition is not such a guard. */
export function guardOperand(original, lang) {
  const m = lang === "js"
    ? original.match(/^\s*(?:\}\s*else\s+)?(?:if|while)\s*\(\s*!?\s*([\w$.]+)\s*(?:(?:!==?|===?)\s*(?:null|undefined)\s*)?(?:\)|&&|\|\|)/)
    : original.match(/^\s*(?:if|elif|while)\s+(?:not\s+)?\(?\s*([\w.]+)\s*(?::=[^:]*)?\)?\s*(?:is\s+(?:not\s+)?None\s*)?(?::|\band\b|\bor\b)/);
  return m ? m[1] : null;
}

/** Why a drawn site is invalid under amendment 1, or null when it may be used. */
export function siteProblem(site, lines, lang, path) {
  const text = lines.join("\n");
  if (isGeneratedFile(path, text)) return "generated file";
  const i = site.line - 1;
  const before = near(lines, i - 6, 6);
  const after = near(lines, i + 1, 3);
  if (site.op === "negate") {
    const operand = guardOperand(site.original, lang);
    if (operand && new RegExp(`(?<![\\w$.])${escape(operand)}(?![\\w$])`).test(after)) return "negated guard whose body uses the guarded value";
  }
  if (site.op === "swallow" && !/\b(except\b|catch\b)/.test(near(lines, i - 4, 4))) return "raise or throw outside an error handler";
  if (site.op === "boolean") {
    const at = [...site.original].findIndex((c, k) => c !== (site.text ?? "")[k]);
    const rest = site.original.slice(at).replace(/^\S+\s*/, "");
    // Amendment 2: the literal may end the line ("" has no word boundary after it).
    if (/^(\[\s*\]|\{\s*\}|""|''|0|null|None|undefined|false|true|False|True)(?![\w$])/.test(rest)) return "boolean operator before a literal default";
  }
  if (site.op === "swapArgs") {
    const m = site.original.match(/\(\s*([\w$]+)\.[\w$]+\s*,\s*([\w$]+)\.[\w$]+\s*\)/);
    if (m && m[1] === m[2]) return "swapped fields of the same object (order-free lists)";
  }
  if (site.op === "constant" && /^\s*(private|public|protected|readonly|static)\b[^=]*=\s*(true|false|0|1)\s*;?\s*$/.test(site.original)) return "class field initializer";
  if (site.op === "wrongVar" && site.text !== null) {
    if (/^\s*[\w$]+\s*,?\s*$/.test(site.original)) return "object shorthand property";
    const changed = site.text.match(/[\w$]+/g)?.find((w) => !new RegExp(`(?<![\\w$.])${escape(w)}(?![\\w$])`).test(site.original));
    if (changed) {
      if (new RegExp(`\\bfor\\b.*\\b(in|of)\\s+${escape(changed)}\\b`).test(before)) return "replacement is the collection being iterated";
      if (new RegExp(`(?<![\\w$.])${escape(changed)}\\s*(:[^=\\n]*)?=\\s*(\\{|\\[|dict\\(|set\\()`).test(near(lines, i - 40, 40))) return "replacement is a container where an object is expected";
    }
  }
  return null;
}
