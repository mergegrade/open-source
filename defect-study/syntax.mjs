// Syntax checks for G2 and G3 (PREREGISTRATION.md, "G2 and G3"): TS/JS through the TypeScript
// compiler's parser, Python through ast.parse. A changed file must not parse worse than the
// original: some repositories' .js files use Flow types, which the TypeScript parser already
// reports at the original, so the rule is "no new parse errors".
import { spawnSync } from "node:child_process";
import { createRequire } from "node:module";
import { language } from "./gpairs.mjs";

const ts = createRequire(import.meta.url)("typescript");

const KIND = { tsx: ts.ScriptKind.TSX, jsx: ts.ScriptKind.JSX, ts: ts.ScriptKind.TS, mts: ts.ScriptKind.TS, cts: ts.ScriptKind.TS, js: ts.ScriptKind.JSX, mjs: ts.ScriptKind.JS, cjs: ts.ScriptKind.JS };

/** Number of parse errors in a file's text (0 = parses). */
export function parseErrors(path, text) {
  const lang = language(path);
  if (lang === "js") {
    const ext = path.split(".").pop().toLowerCase();
    const file = ts.createSourceFile(path, text, ts.ScriptTarget.Latest, false, KIND[ext] ?? ts.ScriptKind.TS);
    return file.parseDiagnostics.length;
  }
  if (lang === "py") {
    for (let attempt = 0; attempt < 2; attempt++) {
      const run = spawnSync("python3", ["-I", "-c", "import ast,sys\ntry:\n ast.parse(sys.stdin.read())\nexcept SyntaxError:\n sys.exit(3)"], { input: text, encoding: "utf8", timeout: 30_000 });
      if (run.status === 0) return 0;
      if (run.status === 3) return 1;
    }
    throw new Error(`python3 ast.parse did not finish for ${path}`);
  }
  throw new Error(`no parser for ${path}`);
}

/** True when the changed text parses at least as well as the original. */
export const stillParses = (path, original, changed) => parseErrors(path, changed) <= parseErrors(path, original);

const SKIP_JS_TOKENS = new Set([ts.SyntaxKind.StringLiteral, ts.SyntaxKind.NoSubstitutionTemplateLiteral, ts.SyntaxKind.TemplateHead, ts.SyntaxKind.TemplateMiddle, ts.SyntaxKind.TemplateTail, ts.SyntaxKind.JsxText]);

const PY_TOKENS = `import io, sys, tokenize
skip = {tokenize.STRING, tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT, tokenize.ENDMARKER}
skip |= {getattr(tokenize, n) for n in ("FSTRING_START", "FSTRING_MIDDLE", "FSTRING_END", "TSTRING_START", "TSTRING_MIDDLE", "TSTRING_END") if hasattr(tokenize, n)}
try:
    print("\\x1f".join(t.string for t in tokenize.generate_tokens(io.StringIO(sys.stdin.read()).readline) if t.type not in skip))
except (tokenize.TokenError, SyntaxError, IndentationError):
    sys.exit(3)`;

/** The file's code tokens, without strings, comments and whitespace, as one string (null when it
 *  cannot be tokenized). */
export function codeTokens(path, text) {
  if (language(path) === "py") {
    // A Python process occasionally hangs at start; cut it after 30 s and try once more.
    for (let attempt = 0; attempt < 2; attempt++) {
      const run = spawnSync("python3", ["-I", "-c", PY_TOKENS], { input: text, encoding: "utf8", maxBuffer: 64 * 1024 * 1024, timeout: 30_000 });
      if (run.status === 0) return run.stdout;
      if (run.status === 3) return null;
    }
    throw new Error(`python3 tokenize did not finish for ${path}`);
  }
  const scanner = ts.createScanner(ts.ScriptTarget.Latest, true, /x$/i.test(path) ? ts.LanguageVariant.JSX : ts.LanguageVariant.Standard, text);
  const out = [];
  // Template literals: the scanner needs telling when a "}" closes a ${...} rather than a block.
  const braces = [];
  for (let kind = scanner.scan(); kind !== ts.SyntaxKind.EndOfFileToken; kind = scanner.scan()) {
    if (kind === ts.SyntaxKind.TemplateHead) braces.push("template");
    else if (kind === ts.SyntaxKind.OpenBraceToken || kind === ts.SyntaxKind.DollarBraceToken) braces.push("block");
    else if (kind === ts.SyntaxKind.CloseBraceToken) {
      if (braces.at(-1) === "template") {
        kind = scanner.reScanTemplateToken(false);
        if (kind === ts.SyntaxKind.TemplateTail) braces.pop();
      } else braces.pop();
    }
    if (!SKIP_JS_TOKENS.has(kind)) out.push(scanner.getTokenText());
  }
  return out.join("\x1f");
}

/** True when the change reaches code: the code tokens differ, not only strings or comments. */
export function codeDiffers(path, a, b) {
  const ta = codeTokens(path, a);
  const tb = codeTokens(path, b);
  return ta !== null && tb !== null && ta !== tb;
}
