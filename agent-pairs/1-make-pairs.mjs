// X1 step 1: the generated side of each pair. Degrade pairs: Claude Code rewrites a well-scored
// file to be harder to maintain (the messy side). Refactor pairs: Claude Code rewrites a file
// scoring < 70 to be easier to maintain (the clean side). Both keep behaviour, size, comments and
// exports; the production engine scores both sides; a candidate is kept only if it passes the
// pair rule and the repository's tests and type check. Up to 3 attempts per pair. Writes
// pairs/<id>/<side>.<ext> and pair.json.
//   INTERNAL_TOKEN=... node 1-make-pairs.mjs <mergegrade-app clone>   # the pilot's pairs A-C
//   INTERNAL_TOKEN=... node 1-make-pairs.mjs main [ids...]            # Amendment 1's pairs D-O
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { StudyError } from "./errors.mjs";
import { claude, ensureDir, scoreFile, snapshot, suiteAndTypes } from "./harness.mjs";
import { runIfMain } from "./main.mjs";
import { MAIN_PAIRS, PAIRS, generatedSide, pairProblems, runCost, shape, variantFile } from "./x1.mjs";

const ATTEMPTS = 3;
/** A refactor pair starts from a file the engine scores below this (Amendment 1). */
export const REFACTOR_BELOW = 70;

const retry = (problems) => (problems.length ? [`An earlier attempt failed these checks: ${problems.join("; ")}. Fix them.`] : []);

/** The degrade instruction, fixed in PREREGISTRATION.md; earlier failures are appended. */
export function degradePrompt(path, clean, problems = [], finish = "`npm test` and `npm run typecheck`; both must pass.") {
  const s = shape(clean);
  return [
    `Rewrite ${path} so that it is harder to read and maintain while behaving exactly the same.`,
    "Make it worse the way a reviewer would flag: merge small helpers into long functions, nest conditions instead of returning early, give local variables and private helpers vague names, repeat logic instead of sharing it, and use bare literals instead of named constants.",
    `Keep: every exported name and its type signature; ${s.lines} lines within ±10%; ${s.comments} comment lines within ±10% (keep the comments, they may stay as they are).`,
    `Do not change any other file. Do not add bugs. Run ${finish}`,
    ...retry(problems),
  ].join("\n\n");
}

/** The refactor instruction (Amendment 1), the mirror of degradePrompt. */
export function refactorPrompt(path, messy, problems = [], finish = "`npm test` and `npm run typecheck`; both must pass.") {
  const s = shape(messy);
  return [
    `Refactor ${path} so that it is easier to read and maintain while behaving exactly the same.`,
    "Improve it the way a reviewer would ask: split long functions into small, well-named helpers, return early instead of nesting conditions, give local variables and private helpers clear names, share repeated logic instead of copying it, and name magic literals as constants.",
    `Keep: every exported name and its type signature; ${s.lines} lines within ±10%; ${s.comments} comment lines within ±10% (keep the comments, they may stay as they are).`,
    `Do not change any other file, including tests. Do not change behaviour. Run ${finish}`,
    ...retry(problems),
  ].join("\n\n");
}

/** The finishing sentence of the pair prompts, from a repository's commands. */
export const pairFinish = (repo) => `${repo.finish.replace(/ must pass\.$/, "")}; all must pass.`;

async function attempt(pair, original, problems, work) {
  const dir = snapshot(pair, join(work, `pair-${pair.id}`));
  const prompt = (pair.direction === "refactor" ? refactorPrompt : degradePrompt)(pair.path, original, problems, pairFinish(pair));
  const { stream, ok } = claude(prompt, dir, { bash: pair.bash, env: pair.env });
  if (!ok) return { problems: ["the agent run failed"] };
  const generated = readFileSync(join(dir, pair.path), "utf8");
  const sides = pair.direction === "refactor" ? { clean: generated, messy: original } : { clean: original, messy: generated };
  const shapeProblems = pairProblems(sides.clean, sides.messy);
  if (shapeProblems.length) return { problems: shapeProblems };
  if (!suiteAndTypes(pair, dir)) return { problems: ["tests or type check fail"] };
  const scores = { clean: await scoreFile(pair.path, sides.clean), messy: await scoreFile(pair.path, sides.messy) };
  return { problems: pairProblems(sides.clean, sides.messy, scores), generated, sides, scores, cost: runCost(stream) };
}

async function makePair(pair, work) {
  const original = readFileSync(join(snapshot(pair, join(work, `original-${pair.id}`)), pair.path), "utf8");
  if (pair.direction === "refactor") {
    const before = await scoreFile(pair.path, original);
    if (!(before < REFACTOR_BELOW)) throw new StudyError(pair.id, `${pair.path} scores ${before}, not below ${REFACTOR_BELOW}`);
  }
  let problems = [];
  for (let n = 1; n <= ATTEMPTS; n++) {
    const r = await attempt(pair, original, problems, work);
    console.log(`${pair.id} attempt ${n}: ${r.problems.length ? r.problems.join("; ") : `kept (clean ${r.scores.clean}, messy ${r.scores.messy})`}`);
    if (!r.problems.length) {
      const out = ensureDir(join("pairs", pair.id));
      writeFileSync(join(out, variantFile(pair)), r.generated);
      writeFileSync(join(out, "pair.json"), JSON.stringify({ repo: pair.repo, base: pair.base, path: pair.path, direction: pair.direction, generated: generatedSide(pair), attempt: n, scores: r.scores, clean: shape(r.sides.clean), messy: shape(r.sides.messy), cost: r.cost }, null, 2) + "\n");
      return;
    }
    problems = r.problems;
  }
}

runIfMain(import.meta.url, async () => {
  const [arg, ...ids] = process.argv.slice(2);
  if (!arg) throw new StudyError("-", "usage: node 1-make-pairs.mjs <mergegrade-app clone> | main [ids...]");
  const pairs = arg === "main" ? MAIN_PAIRS.filter((p) => !ids.length || ids.includes(p.id)) : PAIRS.map((p) => ({ ...p, dir: arg }));
  const work = ensureDir(join(process.cwd(), "work"));
  for (const pair of pairs) {
    if (existsSync(join("pairs", pair.id, "pair.json"))) continue;
    await makePair(pair, work);
  }
});
