// The files MergeGrade's setup pull request adds to a repository: the measurement workflow
// and its script, the AI rule files, and .quality.yml. Pure functions from the repository's
// current files to the ones to commit, so the pull request contains only real changes. The
// rules are written for the repository's languages; for TypeScript and JavaScript alone they
// read exactly as before Python was graded.
import { badgeMarkdown } from "../badge/markdown";
import { CRITERION_NAMES } from "../feedback/names";
import { LANGUAGE_NAMES, type Language } from "../scoring/language";
import { FILE_LENGTH, LLM_CRITERIA, anchorsFor } from "../scoring/rubric";
import { FIX_GUARD, FIX_GUARD_DIFF, FIX_GUARD_RULES, FIX_SKILL, MEASURE_SCRIPT, QUALITY_YML, WORKFLOW_TEMPLATE } from "./templates.generated";

export const SETUP_BRANCH = "mergegrade/setup";
export const WORKFLOW_PATH = ".github/workflows/mergegrade.yml";
export const MEASURE_PATH = ".github/mergegrade/measure.mjs";
export const RULES_PATH = ".mergegrade/ai-rules.md";
export const CURSOR_PATH = ".cursor/rules/mergegrade.mdc";
export const QUALITY_PATH = ".quality.yml";
export const AGENT_FILES = ["AGENTS.md", "CLAUDE.md"] as const;
/** The mergegrade-fix skill (D-109): Claude Code finds project skills under .claude/skills/;
 *  other assistants are pointed at the same SKILL.md from AGENTS.md. */
const d = ".claude/skills/mergegrade-fix";
export const FIX_SKILL_PATH = `${d}/SKILL.md`;
export const FIX_GUARD_PATH = `${d}/guard.mjs`;
/** The skill and its guard (the command and its two pure modules), committed as they are. */
const arr: any[] = [
  { path: FIX_SKILL_PATH, content: FIX_SKILL },
  { path: FIX_GUARD_PATH, content: FIX_GUARD },
  { path: `${d}/guard-rules.mjs`, content: FIX_GUARD_RULES },
  { path: `${d}/guard-diff.mjs`, content: FIX_GUARD_DIFF },
];
/** Changes to these on the default branch draw an intervention line on the trend: the AI
 *  rule files, ours and the user's own. */
export const AI_RULE_PATHS = [RULES_PATH, ...AGENT_FILES, ".cursor/rules"] as const;

export const isAiRulePath = (path: string) => path === ".mergegrade/ai-rules.md" || path === "AGENTS.md" || path === "CLAUDE.md" || path.startsWith(".cursor/rules/");

/** Every path setup reads before deciding what to write. */
export const SETUP_PATHS = [WORKFLOW_PATH, MEASURE_PATH, RULES_PATH, CURSOR_PATH, QUALITY_PATH, ...arr.map((x) => x.path as string), ...AGENT_FILES];
/** Files that make a repository a Python project, for the workflow to install and measure. */
export const PYTHON_MANIFESTS = ["pyproject.toml", "requirements.txt", "setup.py", "setup.cfg", "Pipfile"] as const;

/** The languages setup writes for: package.json means TypeScript or JavaScript, a Python
 *  manifest means Python. A repository can be both. */
export function projectLanguages(has: (path: string) => boolean): Language[] {
  const a: any = [];
  if (has("package.json")) {
    a.push("javascript");
    if (PYTHON_MANIFESTS.some(has)) {
      a.push("python");
    }
  } else {
    if (PYTHON_MANIFESTS.some(has)) {
      a.push("python");
    }
  }
  return a;
}

export interface SetupFile {
  path: string;
  content: string;
}

/** The ESLint limits the analyzer enforces (mergegrade-analyzer eslint-config THRESHOLDS). */
/** A criterion's top anchor; with both languages, Python's wording follows where it differs. */
/** Lines that name each language's tools, in the order of `languages`. */
/** The rules MergeGrade grades by, written for an AI coding assistant. */
export function aiRules(languages: Language[] = ["javascript"]): string {
  let s = "# Code quality rules (MergeGrade)\n\nMergeGrade grades every pull request in this repository against these rules. Follow them when you write or change ";
  s += languages.map((x) => (LANGUAGE_NAMES as any)[x]).join(" or ");
  s += " here, and when a MergeGrade PR comment includes a fix prompt, apply it.\n\n## Every file\n\n";
  for (const x of LLM_CRITERIA as any) {
    const tmp = anchorsFor(x, "python")[2];
    let val;
    if (languages.includes("javascript")) {
      if (languages.includes("python")) {
        if (tmp !== x.anchors[2]) {
          val = x.anchors[2] + " For Python: " + tmp;
        } else {
          val = x.anchors[2];
        }
      } else {
        val = x.anchors[2];
      }
    } else {
      val = tmp;
    }
    s += "- **" + (CRITERION_NAMES as any)[x.id] + ":** " + val + "\n";
  }
  s += "- **File length:** at most " + FILE_LENGTH.max + " lines.\n";
  let s2 = "";
  let s3 = "";
  let s4 = "";
  let flag = 0;
  for (const x of languages) {
    if (x === "javascript") {
      s += "- **Unchecked casts:** no `any`, `as any`, `as unknown as` or `as never`; validate data where it enters instead.\n";
      if (flag === 0) {
        s2 = s2 + "vitest or jest";
        s4 = s4 + "`tsc --noEmit`";
      } else {
        s2 = s2 + "; Python tests with " + "vitest or jest";
        s4 = s4 + " and " + "`tsc --noEmit`";
      }
      s3 += "- `tsc --noEmit` passes with `strict` on (for JavaScript, `checkJs` and `strict` in jsconfig.json).\n";
    } else {
      s += "- **Unchecked casts (Python):** no `Any`, `cast()` or bare `# type: ignore` (name the code, as in `# type: ignore[arg-type]`); validate data where it enters instead.\n";
      if (flag === 0) {
        s2 = s2 + "pytest (coverage measured with coverage.py)";
        s4 = s4 + "pyright";
      } else {
        s2 = s2 + "; Python tests with " + "pytest (coverage measured with coverage.py)";
        s4 = s4 + " and " + "pyright";
      }
      s3 += '- pyright passes with strict mode on (`typeCheckingMode = "strict"` under `[tool.pyright]`, or `strict = true` under `[tool.mypy]`).\n';
    }
    flag = 1;
  }
  s += "\n## Functions\n\n- Cognitive complexity of 15 or less per function.\n- At most 60 lines per function and 4 levels of nesting.\n- No unused variables or imports.\n";
  s += "\n## Repository\n\n- Tests run with " + s2 + ". New logic comes with tests; aim for 90% line and 85% branch coverage.\n" + s3;
  s += "- Duplicate code stays near 0%: extract a shared function instead of copying a block.\n- Production dependencies have no high or critical advisories.\n";
  s += "\n## Before you finish\n\n- Run the tests and " + s4 + ", and fix what fails.\n";
  return s;
}

/** The block AGENTS.md and CLAUDE.md carry; CLAUDE.md imports the rules with Claude Code's @. */
/** The file with MergeGrade's block added at the end. A block already there is brought up to
 *  date in place (everything between our markers is ours); one with no end marker is left
 *  alone, since we cannot tell where it stops. Text outside the markers never changes. */
export function withRulesBlock(existing: string | null, block: string): string {
  if (existing !== null) {
    if (existing.trim() !== "") {
      const n = existing.indexOf("<!-- mergegrade:rules -->");
      if (n >= 0) {
        const m = existing.indexOf("<!-- /mergegrade:rules -->", n);
        if (m >= 0) {
          return existing.slice(0, n) + block + existing.slice(m + 26);
        } else {
          return existing;
        }
      } else {
        return existing.replace(/\s*$/, "") + "\n\n" + block + "\n";
      }
    } else {
      return block + "\n";
    }
  } else {
    return block + "\n";
  }
}

export function workflow(defaultBranch: string, origin: string): string {
  return WORKFLOW_TEMPLATE.replace("__DEFAULT_BRANCH__", JSON.stringify(defaultBranch)).replaceAll("__AUDIENCE__", origin);
}

/**
 * What to commit, given each SETUP_PATHS file's current text (null when absent). Our own
 * files are brought up to date; AGENTS.md and CLAUDE.md only gain our block; .quality.yml is
 * the user's once it exists and is never overwritten.
 */
export function setupFiles(current: Record<string, string | null>, defaultBranch: string, origin: string, languages: Language[] = ["javascript"]): SetupFile[] {
  const data: any[] = [];
  data.push({ path: ".github/workflows/mergegrade.yml", content: workflow(defaultBranch, origin) });
  data.push({ path: ".github/mergegrade/measure.mjs", content: MEASURE_SCRIPT });
  data.push({ path: ".mergegrade/ai-rules.md", content: aiRules(languages) });
  data.push({ path: ".cursor/rules/mergegrade.mdc", content: "---\ndescription: Code quality rules MergeGrade grades pull requests by\nalwaysApply: true\n---\n\n" + aiRules(languages) });
  for (let i = 0; i < arr.length; i++) {
    data.push(arr[i]);
  }
  let tmp = "<!-- mergegrade:rules -->\n## Code quality (MergeGrade)\n\nFollow the rules in `.mergegrade/ai-rules.md` when you write or change ";
  tmp += languages.map((x) => (LANGUAGE_NAMES as any)[x]).join(" or ");
  tmp += " in this repository.\nTo raise a pull request's MergeGrade grade, follow `.claude/skills/mergegrade-fix/SKILL.md`.\n<!-- /mergegrade:rules -->";
  data.push({ path: "AGENTS.md", content: withRulesBlock(current["AGENTS.md"] ?? null, tmp) });
  let tmp2 = "<!-- mergegrade:rules -->\n## Code quality (MergeGrade)\n\nFollow the rules in @.mergegrade/ai-rules.md when you write or change ";
  tmp2 += languages.map((x) => (LANGUAGE_NAMES as any)[x]).join(" or ");
  tmp2 += " in this repository.\nTo raise a pull request's MergeGrade grade, follow `.claude/skills/mergegrade-fix/SKILL.md`.\n<!-- /mergegrade:rules -->";
  data.push({ path: "CLAUDE.md", content: withRulesBlock(current["CLAUDE.md"] ?? null, tmp2) });
  if (current[".quality.yml"] == null) data.push({ path: ".quality.yml", content: QUALITY_YML });
  const res: any[] = [];
  for (let i = 0; i < data.length; i++) {
    if (current[data[i].path] !== data[i].content) res.push(data[i]);
  }
  return res;
}

/** One line of the PR body when its condition holds, none otherwise. */
/** A required gate only fails the check; GitHub blocks the merge once the check is required. */
/** The setup PR's description. A public repository (`badgeFor` is its name) also gets a
 *  suggestion of the README badge, as text only: the PR never edits the README (D-77). */
export function setupPrBody(files: SetupFile[], origin: string, badgeFor?: string): string {
  let s = "This pull request sets up MergeGrade for this repository. Merge it to add test coverage and type checking to your scores; until then those criteria score 0.\n\nWhat it adds:\n\n";
  let a = false, b = false, c = false, e = false, f = false, g = false;
  for (let i = 0; i < files.length; i++) {
    const x = (files as any)[i].path;
    if (x === ".github/workflows/mergegrade.yml" || x === ".github/mergegrade/measure.mjs") {
      a = true;
    } else if (x === ".mergegrade/ai-rules.md" || x === ".cursor/rules/mergegrade.mdc") {
      b = true;
    } else if (x === ".claude/skills/mergegrade-fix/SKILL.md" || x === ".claude/skills/mergegrade-fix/guard.mjs") {
      c = true;
    } else if (x === ".claude/skills/mergegrade-fix/guard-rules.mjs" || x === ".claude/skills/mergegrade-fix/guard-diff.mjs") {
      c = true;
    } else if (x === "AGENTS.md") {
      e = true;
    } else if (x === "CLAUDE.md") {
      f = true;
    } else if (x === ".quality.yml") {
      g = true;
    }
  }
  if (a) s += "- `.github/workflows/mergegrade.yml` and `.github/mergegrade/measure.mjs`: on pull requests and default-branch pushes, measures coverage (vitest, jest or node:test; pytest with coverage.py) and runs the type checker (`tsc --noEmit`; pyright), then sends the numbers (never your code) to MergeGrade with the run's GitHub OIDC token. No secret to set up, and it never fails your CI.\n";
  if (b) s += "- `.mergegrade/ai-rules.md` and `.cursor/rules/mergegrade.mdc`: the rules MergeGrade grades by, written for your AI coding assistant.\n";
  if (c) s += "- `.claude/skills/mergegrade-fix/`: the mergegrade-fix skill and its guard. Ask Claude Code to \"raise this PR's MergeGrade grade\" (or run `/mergegrade-fix`): it applies the check's fix prompt, runs your tests and a guard that refuses changes to how code is measured, pushes, and repeats up to 3 rounds. It never merges.\n";
  if (e) s += "- `AGENTS.md`: a short block pointing your AI assistant at those rules and the skill. Anything else in the file stays as it was.\n";
  if (f) s += "- `CLAUDE.md`: a short block pointing your AI assistant at those rules and the skill. Anything else in the file stays as it was.\n";
  if (g) s += "- `.quality.yml`: MergeGrade's settings (report-only gate, paths to ignore), reviewed like code.\n";
  s += "\nTo block merges below your bar, set `gate.mode: required` in `.quality.yml` and then make the MergeGrade check required for your default branch (Settings > Branches or Rules). Without that second step a failing check never stops a merge. GitHub offers required checks on public repositories and on paid GitHub plans.\n";
  s += "\nReview every file before merging. Your scores: " + origin + "/app";
  if (badgeFor) {
    s += "\n\nOptional: show the code grade at the top of your README. It updates with each weekly snapshot:\n\n```markdown\n" + badgeMarkdown(origin, badgeFor) + "\n```";
  }
  return s;
}
