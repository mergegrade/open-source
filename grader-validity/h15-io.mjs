// H15/H16 I/O shared by h15-pick.mjs and h15-run.mjs: the local engine (never production), the
// app's own code at 81171d0 imported read-only (fixPrompt, the path rule, criterion names), and
// mergegrade-analyzer 7b5ffd1 run locally (Amendment 1).
//   H15_APP       app checkout at 81171d0 (default ../../app-v6e)
//   H15_ANALYZER  analyzer checkout at 7b5ffd1 (default ../../analyzer-deploy)
//   H15_ENGINE    local engine (default http://127.0.0.1:8787); only localhost is accepted
//   H15_DATA      data folder outside the repository (default ~/h15-data)
//   INTERNAL_TOKEN  bearer token for /internal/score-file (never printed)
import { appendFileSync, existsSync, mkdirSync, readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { homedir } from "node:os";
import { join, resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { execFileSync } from "node:child_process";

const here = import.meta.dirname;
export const APP = resolve(process.env.H15_APP ?? join(here, "../../app-v6e"));
export const ANALYZER = resolve(process.env.H15_ANALYZER ?? join(here, "../../analyzer-deploy"));
export const ENGINE = process.env.H15_ENGINE ?? "http://127.0.0.1:8787";
export const DATA = resolve(process.env.H15_DATA ?? join(homedir(), "h15-data"));
export const APP_COMMIT = "81171d0";
export const ANALYZER_COMMIT = "7b5ffd1";
export const PRICE_PER_TOKEN = 0.24e-6;
export const COST_CAP = 3;
const LEDGER = () => join(DATA, "engine.jsonl");
// Read once and removed from the environment, so no child process (the agent, tests) inherits it.
const TOKEN = process.env.INTERNAL_TOKEN;
delete process.env.INTERNAL_TOKEN;

export const ensureDir = (d) => (mkdirSync(d, { recursive: true }), d);

/** Both checkouts must be at the preregistered commits, with no tracked change. */
export function checkCheckouts() {
  for (const [dir, want] of [[APP, APP_COMMIT], [ANALYZER, ANALYZER_COMMIT]]) {
    const head = execFileSync("git", ["-C", dir, "rev-parse", "--short=7", "HEAD"], { encoding: "utf8" }).trim();
    const dirty = execFileSync("git", ["-C", dir, "status", "--porcelain", "--untracked-files=no"], { encoding: "utf8" }).trim();
    if (head !== want || dirty) throw new Error(`${dir} is at ${head}${dirty ? " with changes" : ""}, not ${want}`);
  }
  if (!/^http:\/\/(127\.0\.0\.1|localhost)(:\d+)?$/.test(ENGINE)) throw new Error(`H15_ENGINE must be local, not ${ENGINE}`);
}

let app;
/** The app's own modules, imported read-only through tsx from the app checkout. */
export async function appModules() {
  if (app) return app;
  const req = createRequire(join(APP, "package.json"));
  const { tsImport } = await import(pathToFileURL(req.resolve("tsx/esm/api")).href);
  const load = (p) => tsImport(join(APP, p), import.meta.url);
  const [prompt, language, names, rubric] = await Promise.all([load("src/feedback/prompt.ts"), load("src/scoring/language.ts"), load("src/feedback/names.ts"), load("src/scoring/rubric.ts")]);
  app = { fixPrompt: prompt.fixPrompt, isScoredPath: language.isScoredPath, CRITERION_NAMES: names.CRITERION_NAMES, RUBRIC_VERSION: rubric.RUBRIC_VERSION };
  return app;
}

/** Engine spend so far (US$), from the ledger in the data folder. */
export function spent() {
  if (!existsSync(LEDGER())) return 0;
  return readFileSync(LEDGER(), "utf8").split("\n").filter(Boolean).reduce((s, l) => s + (JSON.parse(l).inputTokens ?? 0) * PRICE_PER_TOKEN, 0);
}

/** One file scored by the local engine with noCache; the ledger keeps tokens, never source.
 *  Throws before a request once the spend reaches the cap. */
export async function scoreLocal(path, source, purpose) {
  if (spent() >= COST_CAP) throw new Error(`engine spend reached US$${COST_CAP}: stopped`);
  const token = TOKEN;
  if (!token) throw new Error("set INTERNAL_TOKEN");
  // A request is retried (at most twice) only when the connection fails before any answer: an idle
  // keep-alive socket closed during a long agent run resets the next request.
  let res;
  for (let attempt = 1; ; attempt++) {
    try {
      res = await fetch(`${ENGINE}/internal/score-file`, {
        method: "POST",
        headers: { authorization: `Bearer ${token}`, "content-type": "application/json" },
        body: JSON.stringify({ path, source, noCache: true }),
      });
      break;
    } catch (err) {
      if (attempt >= 3) throw err;
    }
  }
  if (res.status !== 200) throw new Error(`engine ${res.status} for ${path}`);
  const out = await res.json();
  const r = out.result ?? {};
  ensureDir(DATA);
  appendFileSync(LEDGER(), JSON.stringify({ at: new Date().toISOString(), purpose, path, status: r.status, inputTokens: r.inputTokens ?? 0 }) + "\n");
  return r;
}

let analyzer;
async function analyzerModules() {
  if (analyzer) return analyzer;
  const req = createRequire(join(ANALYZER, "package.json"));
  const [{ analyzeDir }, { rubricConfig, functionCounter }, { ESLint }] = await Promise.all([
    import(pathToFileURL(join(ANALYZER, "src/analyze.mjs")).href),
    import(pathToFileURL(join(ANALYZER, "src/eslint-config.mjs")).href),
    import(pathToFileURL(req.resolve("eslint")).href),
  ]);
  analyzer = { analyzeDir, rubricConfig, functionCounter, ESLint };
  return analyzer;
}

/** The analyzer's per-file result for `paths` of a checkout, as production gets it (PR mode):
 *  { path: { lines, functions, issues, ... } }. */
export async function analyzerFiles(dir, paths) {
  const { analyzeDir } = await analyzerModules();
  return (await analyzeDir(dir, { mode: "pr", paths })).perFile ?? {};
}

const num = (re) => (m) => {
  const x = re.exec(m.message);
  return x ? Number(x[1]) : null;
};
const MEASURES = {
  "sonarjs/cognitive-complexity": ["ccMax", num(/from (\d+) to/)],
  "max-depth": ["depthMax", num(/\((\d+)\)/)],
  "max-lines-per-function": ["longest", num(/\((\d+)\)/)],
};

/** The structural rule's measures of one file's text, with the analyzer's own rules at threshold
 *  0: { functions, longest, ccMax, depthMax }, or null when ESLint cannot parse it. */
export async function measures(dir, path, text) {
  const { rubricConfig, ESLint } = await analyzerModules();
  const counts = new Map();
  const config = rubricConfig(counts).map((c) => ({
    ...c,
    rules: {
      "mg/count-functions": "error",
      "sonarjs/cognitive-complexity": ["error", 0],
      "max-depth": ["error", 0],
      "max-lines-per-function": ["error", { max: 0, skipBlankLines: true, skipComments: true }],
    },
  }));
  const eslint = new ESLint({ cwd: dir, overrideConfigFile: true, errorOnUnmatchedPattern: false, overrideConfig: config });
  const file = join(dir, path);
  const [r] = await eslint.lintText(text, { filePath: file });
  if (!r || r.messages.some((m) => m.fatal)) return null;
  const out = { functions: counts.get(file) ?? 0, longest: 0, ccMax: 0, depthMax: 0 };
  for (const m of r.messages) {
    const spec = MEASURES[m.ruleId];
    if (!spec) continue;
    const v = spec[1](m);
    if (v != null) out[spec[0]] = Math.max(out[spec[0]], v);
  }
  return out;
}
