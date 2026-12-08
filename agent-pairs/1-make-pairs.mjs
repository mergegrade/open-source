// X1 step 1: the messy side of each pair. Claude Code rewrites the clean file (mergegrade-app at
// BASE_COMMIT) to be harder to maintain with the same behaviour, size, comments and exports; the
// production engine scores both; a candidate is kept only if it passes the pair rule, the app's
// tests and type check. Up to 3 attempts per pair. Writes pairs/<id>/messy.ts and pair.json.
//   INTERNAL_TOKEN=... node 1-make-pairs.mjs <mergegrade-app clone with node_modules>
import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { StudyError } from "./errors.mjs";
import { claude, ensureDir, passes, scoreFile, snapshot } from "./harness.mjs";
import { runIfMain } from "./main.mjs";
import { PAIRS, pairProblems, runCost, shape } from "./x1.mjs";

const ATTEMPTS = 3;

/** The degrade instruction, fixed in PREREGISTRATION.md; earlier failures are appended. */
export function degradePrompt(path, clean, problems = []) {
  const s = shape(clean);
  return [
    `Rewrite ${path} so that it is harder to read and maintain while behaving exactly the same.`,
    "Make it worse the way a reviewer would flag: merge small helpers into long functions, nest conditions instead of returning early, give local variables and private helpers vague names, repeat logic instead of sharing it, and use bare literals instead of named constants.",
    `Keep: every exported name and its type signature; ${s.lines} lines within ±10%; ${s.comments} comment lines within ±10% (keep the comments, they may stay as they are).`,
    "Do not change any other file. Do not add bugs. Run `npm test` and `npm run typecheck`; both must pass.",
    ...(problems.length ? [`An earlier attempt failed these checks: ${problems.join("; ")}. Fix them.`] : []),
  ].join("\n\n");
}

async function attempt(appDir, pair, clean, problems, work) {
  const dir = snapshot(appDir, join(work, `pair-${pair.id}`));
  const { stream, ok } = claude(degradePrompt(pair.path, clean, problems), dir);
  if (!ok) return { problems: ["the agent run failed"] };
  const messy = readFileSync(join(dir, pair.path), "utf8");
  const shapeProblems = pairProblems(clean, messy);
  if (shapeProblems.length) return { problems: shapeProblems };
  if (!passes("npm", ["test", "--silent"], dir) || !passes("npm", ["run", "typecheck", "--silent"], dir)) return { problems: ["tests or type check fail"] };
  const scores = { clean: await scoreFile(pair.path, clean), messy: await scoreFile(pair.path, messy) };
  return { problems: pairProblems(clean, messy, scores), messy, scores, cost: runCost(stream) };
}

runIfMain(import.meta.url, async () => {
  const appDir = process.argv[2];
  if (!appDir) throw new StudyError("-", "usage: node 1-make-pairs.mjs <mergegrade-app clone>");
  const work = ensureDir(join(process.cwd(), "work"));
  for (const pair of PAIRS) {
    const clean = readFileSync(join(snapshot(appDir, join(work, "clean")), pair.path), "utf8");
    let problems = [];
    for (let n = 1; n <= ATTEMPTS; n++) {
      const r = await attempt(appDir, pair, clean, problems, work);
      console.log(`${pair.id} attempt ${n}: ${r.problems.length ? r.problems.join("; ") : `kept (clean ${r.scores.clean}, messy ${r.scores.messy})`}`);
      if (!r.problems.length) {
        const out = ensureDir(join("pairs", pair.id));
        writeFileSync(join(out, "messy.ts"), r.messy);
        writeFileSync(join(out, "pair.json"), JSON.stringify({ path: pair.path, attempt: n, scores: r.scores, clean: shape(clean), messy: shape(r.messy), cost: r.cost }, null, 2) + "\n");
        break;
      }
      problems = r.problems;
    }
  }
});
