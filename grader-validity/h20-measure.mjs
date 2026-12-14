// H20/H22: per-function cognitive complexity and the analyzer's line findings for every
// fetched file version (h20-PREREGISTRATION.md, h22-PREREGISTRATION.md).
//   ANALYZER=../../mergegrade-analyzer H2X_DATA=~/h2x-data PYTHON=/path/to/venv/bin/python \
//     node h20-measure.mjs h20-targets.csv h22-targets.csv > h2x-measures.jsonl
// JS/TS go through ESLint here with the analyzer's own config (mergegrade-analyzer 7b5ffd1);
// Python goes to h20_measure_py.py. One JSON line per file version:
//   { repo, sha, path, lang, status: ok|parse_error|not_fetched, lines, cc: [..], findings: [{rule,line,endLine}] }
// The output holds numbers and rule names only, never source text, so it may be committed.
import { readFile, access } from "node:fs/promises";
import { join, resolve } from "node:path";
import { homedir } from "node:os";
import { createRequire } from "node:module";
import { spawnSync } from "node:child_process";
import { pathToFileURL } from "node:url";
import { parseCsv, uniqueVersions } from "./h20-fetch.mjs";

export const JS_EXT = /\.(ts|tsx|js|jsx|mjs|cjs)$/;
export const PY_EXT = /\.py$/;
// File-level and parse findings carry no place (h22 preregistration).
const NO_PLACE = new Set(["max-lines", "parse-error"]);

/** The complexity value in a sonarjs message: "...Cognitive Complexity from 23 to the 0 allowed." */
export function ccFromMessage(message) {
  const m = /from (\d+) to/.exec(message);
  return m ? Number(m[1]) : null;
}

/** Line count as the null distribution uses it: lines of the text, a final newline adding none. */
export function lineCount(text) {
  if (!text.length) return 0;
  return text.replace(/\r\n/g, "\n").replace(/\n$/, "").split("\n").length;
}

async function exists(p) {
  try { await access(p); return true; } catch { return false; }
}

async function loadAnalyzer(dir) {
  const { rubricConfig } = await import(pathToFileURL(join(dir, "src/eslint-config.mjs")).href);
  const req = createRequire(join(dir, "package.json"));
  const { ESLint } = await import(pathToFileURL(req.resolve("eslint")).href);
  return { rubricConfig, ESLint };
}

/** Two linters: the analyzer's rubric as is (findings), and cognitive complexity at threshold 0. */
function makeLinters({ rubricConfig, ESLint }, cwd) {
  const options = (config) => ({ cwd, overrideConfigFile: true, errorOnUnmatchedPattern: false, overrideConfig: config });
  const rubric = rubricConfig(new Map());
  const ccOnly = rubricConfig(new Map()).map((c) => ({ ...c, rules: { "sonarjs/cognitive-complexity": ["error", 0] } }));
  return { findings: new ESLint(options(rubric)), cc: new ESLint(options(ccOnly)) };
}

async function measureJs(linters, file, text) {
  const [f] = await linters.findings.lintText(text, { filePath: file });
  if (f.messages.some((m) => m.fatal)) return { status: "parse_error" };
  const [c] = await linters.cc.lintText(text, { filePath: file });
  const cc = c.messages.filter((m) => m.ruleId === "sonarjs/cognitive-complexity").map((m) => ccFromMessage(m.message)).filter((v) => v !== null);
  const findings = f.messages
    .filter((m) => m.ruleId && m.ruleId !== "mg/count-functions" && !NO_PLACE.has(m.ruleId))
    .map((m) => ({ rule: m.ruleId, line: m.line, endLine: m.endLine ?? m.line }));
  return { status: "ok", cc, findings };
}

async function main(files) {
  const root = resolve(process.env.H2X_DATA ?? join(homedir(), "h2x-data"));
  const analyzer = await loadAnalyzer(resolve(process.env.ANALYZER ?? "../../mergegrade-analyzer"));
  const linters = makeLinters(analyzer, root);
  const rows = (await Promise.all(files.map(async (f) => parseCsv(await readFile(f, "utf8"))))).flat();
  const versions = uniqueVersions(rows);
  const py = [];
  let n = 0;
  for (const v of versions) {
    const file = join(root, v.repo, v.sha, v.path);
    const base = { repo: v.repo, sha: v.sha, path: v.path };
    if (!(await exists(file))) { console.log(JSON.stringify({ ...base, status: "not_fetched" })); continue; }
    if (PY_EXT.test(v.path)) { py.push({ ...base, rel: join(v.repo, v.sha, v.path) }); continue; }
    if (!JS_EXT.test(v.path)) continue;
    const text = await readFile(file, "utf8");
    const out = await measureJs(linters, file, text);
    console.log(JSON.stringify({ ...base, lang: "js", lines: lineCount(text), cc: [], findings: [], ...out }));
    if (++n % 200 === 0) console.error(`js ${n}`);
  }
  if (!py.length) return;
  const run = spawnSync(process.env.PYTHON ?? "python3", [join(import.meta.dirname, "h20_measure_py.py"), resolve(process.env.ANALYZER ?? "../../mergegrade-analyzer"), root], {
    input: JSON.stringify(py), encoding: "utf8", maxBuffer: 1 << 28,
  });
  if (run.status !== 0) throw new Error(`h20_measure_py.py failed: ${run.stderr}`);
  process.stdout.write(run.stdout);
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? "").href) await main(process.argv.slice(2));
