// H4's data and analysis, pure: the exception-handling anti-patterns that de Pádua and Shang
// (MSR 2018) found linked to defects, counted per file by rule, then tested against fixes the
// same way as M2b. Counting is textual (no parser): it reads handlers, not strings or comments
// that merely mention them, well enough for a per-file count.
import { HYPOTHESES } from "./criteria.mjs";
import { StudyError } from "./errors.mjs";
import { logistic, normalPValue } from "./stats.mjs";
import { fileKey } from "./study.mjs";

const PYTHON = /\.py$/;
/** A JS/TS catch clause and the body up to its first closing brace (nested braces end it early,
 *  which only makes a body look non-empty: the count errs towards fewer dummy handlers). */
const JS_CATCH = /\bcatch\s*(?:\(\s*[\w$]*\s*(?::\s*[\w$]+\s*)?\))?\s*\{([^{}]*)\}/g;
const PY_EXCEPT = /^([ \t]*)except\b([^:\n]*):[ \t]*(?:#.*)?\n?((?:\1[ \t]+.*\n?|[ \t]*\n)*)/gm;
const ONLY_COMMENTS = /^(?:\s|\/\/[^\n]*|\/\*[\s\S]*?\*\/)*$/;
const LOG_ONLY = /^(?:\s|\/\/[^\n]*|\/\*[\s\S]*?\*\/|console\.\w+\([^;]*\);?)*$/;

/** Counts in one file: handlers, dummy handlers (empty or comment-only), log-only handlers, and
 *  for Python bare or broad excepts (no type, Exception, BaseException). */
export function countPatterns(path, source) {
  const counts = { handlers: 0, dummy: 0, logOnly: 0, broad: 0 };
  if (PYTHON.test(path)) {
    for (const [, , types, body] of source.matchAll(PY_EXCEPT)) {
      counts.handlers++;
      const statements = body.split("\n").map((l) => l.replace(/#.*/, "").trim()).filter(Boolean);
      if (statements.length === 0 || statements.every((s) => s === "pass" || s === "...")) counts.dummy++;
      else if (statements.every((s) => /^(?:logger|logging|log)\.\w+\(|^print\(/.test(s))) counts.logOnly++;
      if (/^\s*(?:\(?\s*(?:Exception|BaseException)\b[^)]*\)?)?\s*(?:as\s+\w+)?\s*$/.test(types)) counts.broad++;
    }
    return counts;
  }
  for (const [, body] of source.matchAll(JS_CATCH)) {
    counts.handlers++;
    if (ONLY_COMMENTS.test(body)) counts.dummy++;
    else if (LOG_ONLY.test(body)) counts.logOnly++;
  }
  return counts;
}

/** H4's pre-named tests, each holding log lines, log prior commits and the repository: any dummy
 *  handler, the number of swallowing handlers (dummy + log-only), and Python's broad excepts. */
export const PATTERN_TESTS = [
  { key: "anyDummy", label: "Any empty or comment-only handler", value: (f) => (f.dummy > 0 ? 1 : 0) },
  { key: "swallowing", label: "Swallowing handlers (log1p of empty + log-only)", value: (f) => Math.log1p(f.dummy + f.logOnly) },
  { key: "broad", label: "Python: bare or broad except (log1p)", value: (f) => Math.log1p(f.broad), python: true },
];

/** outcomes.csv, prior.csv, patterns.csv and criteria.csv joined, as numbers. */
export function toPatternFiles(outcomes, prior, patterns, criteria) {
  const priorOf = new Map(prior.map((r) => [fileKey(r), Number(r.priorCommits)]));
  const patternOf = new Map(patterns.map((r) => [fileKey(r), r]));
  const criteriaOf = new Map(criteria.map((r) => [fileKey(r), r]));
  return outcomes.flatMap((o) => {
    const p = patternOf.get(fileKey(o));
    const prior = priorOf.get(fileKey(o));
    if (!p || prior === undefined) return [];
    const c = criteriaOf.get(fileKey(o));
    return [{
      repo: o.repo,
      python: PYTHON.test(o.path),
      fixed: Number(o.fixed),
      logLines: Math.log(Math.max(1, Number(o.lines))),
      logPrior: Math.log1p(prior),
      handlers: Number(p.handlers),
      dummy: Number(p.dummy),
      logOnly: Number(p.logOnly),
      broad: Number(p.broad),
      errorHandling: c && c.error_handling !== "" ? Number(c.error_handling) : null,
    }];
  });
}

/** The pattern's odds ratio, or null when the model cannot be fitted (the pattern never or always
 *  occurs, or moves exactly with a repository). */
function effect(files, column, extra = () => []) {
  try {
    return fitEffect(files, column, extra);
  } catch (err) {
    if (err instanceof StudyError) return null;
    throw err;
  }
}

function fitEffect(files, column, extra) {
  const repos = [...new Set(files.map((f) => f.repo))].sort();
  const X = files.map((f) => [column(f), ...extra(f), f.logLines, f.logPrior, ...repos.slice(1).map((r) => (f.repo === r ? 1 : 0))]);
  const [, e] = logistic(X, files.map((f) => f.fixed));
  return { n: files.length, with: files.filter((f) => column(f) > 0).length, or: Math.exp(e.coef), low: Math.exp(e.coef - 1.96 * e.se), high: Math.exp(e.coef + 1.96 * e.se), p: normalPValue(e.coef / e.se) };
}

const row = (label, e) => (e ? `| ${label} | ${e.n} | ${e.with} | ${e.or.toFixed(2)} (${e.low.toFixed(2)}–${e.high.toFixed(2)}) | ${e.p < 0.001 ? "<0.001" : e.p.toFixed(3)} |` : `| ${label} | – | – | could not be fitted | – |`);

export function patternsMarkdown(files) {
  const tests = PATTERN_TESTS.map((t) => ({ ...t, e: effect(t.python ? files.filter((f) => f.python) : files, t.value) }));
  const judged = files.filter((f) => f.errorHandling !== null);
  const both = effect(judged, (f) => (f.dummy > 0 ? 1 : 0), (f) => [f.errorHandling]);
  return [
    "# Exception-handling patterns and fixes (H4): results",
    "",
    `${files.length} files; ${files.filter((f) => f.handlers > 0).length} have at least one handler. Odds ratio of a fix in the 90 days after 2026-06-01, holding log lines, log prior-90-day commits and the repository. **Above 1 means files with the pattern get fixed more.** Named before analysis${HYPOTHESES.includes("error_handling") ? "; M2b's error_handling criterion is the comparison" : ""}.`,
    "",
    "| Pattern | Files | With pattern | Odds ratio (95% CI) | p |",
    "|---|---:|---:|---|---:|",
    ...tests.map((t) => row(t.label, t.e)),
    "",
    `Any empty handler, also holding the error_handling score (${judged.length} files): ${both ? `${both.or.toFixed(2)} (${both.low.toFixed(2)}–${both.high.toFixed(2)}), p ${both.p.toFixed(3)}` : "could not be fitted"}. If the pattern keeps its effect here, the rule sees something the judgment misses.`,
    "",
  ].join("\n");
}
