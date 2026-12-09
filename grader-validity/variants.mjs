// Builds V1's variants: for every sample file, I1 (formatter), I2–I3 and D1–D6, written to
// work/variants/<id>/<kind><ext>, and manifest.csv with each variant's applicability, line ratio
// and sha256 (so a run on another machine can check it built the same texts).
//   node variants.mjs   (needs ruff 0.16.9 on PATH and npm ci here)
import { createHash } from "node:crypto";
import { execFileSync } from "node:child_process";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import * as prettier from "prettier";
import ts from "typescript";
import { formatCsv, parseCsv } from "../validity-study/csv.mjs";
import { JS_TRANSFORMS } from "./transforms-js.mjs";

export const KINDS = ["I1", "I2", "I3", "D1", "D2", "D3", "D4", "D5", "D6"];
const lineCount = (s) => s.replace(/\n$/, "").split("\n").length;
const sha = (s) => createHash("sha256").update(s).digest("hex");

/** Applicable: the rule changed the file, and for a degradation the length stayed within ±10%. */
export function applicable(kind, original, variant) {
  if (variant === original) return false;
  if (kind.startsWith("I")) return true;
  const ratio = lineCount(variant) / lineCount(original);
  return ratio >= 0.9 && ratio <= 1.1;
}

async function reformat(path, text, python) {
  if (python) {
    const run = (width) => execFileSync("ruff", ["format", "--line-length", String(width), "--stdin-filename", path, "-"], { input: text, encoding: "utf8" });
    const wide = run(120);
    return wide === text ? run(60) : wide;
  }
  const run = (printWidth) => prettier.format(text, { filepath: path, printWidth });
  const wide = await run(120);
  return wide === text ? run(60) : wide;
}

function pythonVariant(kind, file) {
  return execFileSync("python3", ["-I", new URL("transforms_py.py", import.meta.url).pathname, kind, file], { encoding: "utf8", maxBuffer: 1 << 26 });
}

function parses(path, text, python) {
  if (python) {
    try {
      execFileSync("python3", ["-I", "-c", "import ast,sys; ast.parse(sys.stdin.read())"], { input: text });
      return true;
    } catch {
      return false;
    }
  }
  const kind = /\.tsx$/.test(path) ? ts.ScriptKind.TSX : /\.ts$/.test(path) ? ts.ScriptKind.TS : /\.jsx$/.test(path) ? ts.ScriptKind.JSX : ts.ScriptKind.JS;
  return ts.createSourceFile(path, text, ts.ScriptTarget.Latest, true, kind).parseDiagnostics.length === 0;
}

async function variantsOf(row) {
  const ext = row.path.match(/\.[^./]+$/)[0];
  const file = `work/src/${row.id}${ext}`;
  const original = readFileSync(file, "utf8");
  const python = row.language === "python";
  const dir = `work/variants/${row.id}`;
  mkdirSync(dir, { recursive: true });
  const out = [];
  for (const kind of KINDS) {
    let text;
    let error = "";
    try {
      text = kind === "I1" ? await reformat(row.path, original, python) : python ? pythonVariant(kind, file) : JS_TRANSFORMS[kind](row.path, original);
    } catch (err) {
      text = original;
      error = String(err.message ?? err).split("\n")[0].slice(0, 120);
    }
    if (text !== original && !parses(row.path, text, python)) error ||= "variant does not parse";
    writeFileSync(`${dir}/${kind}${ext}`, text);
    out.push({
      id: row.id, kind, applicable: !error && applicable(kind, original, text) ? 1 : 0,
      lineRatio: (lineCount(text) / lineCount(original)).toFixed(3), sha256: sha(text), error,
    });
  }
  return out;
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const rows = parseCsv(readFileSync("sample.csv", "utf8"));
  const manifest = [];
  for (const row of rows) manifest.push(...(await variantsOf(row)));
  writeFileSync("manifest.csv", formatCsv(manifest));
  for (const kind of KINDS) {
    const k = manifest.filter((m) => m.kind === kind);
    console.log(kind, "applicable", k.filter((m) => m.applicable === 1).length, "errors", k.filter((m) => m.error).length);
  }
}
