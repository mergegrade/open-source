// H15/H16 prompts (H15-PREREGISTRATION.md, "Runs"; Amendment 1). Prompt P is the text the product's
// fixPrompt([file], "lowest") of mergegrade-app 81171d0 returns, imported read-only from the app
// checkout, for a record that combines the local engine's score and criteria with the analyzer's
// findings; prompt G is the generic instruction. Both end with the same footer (h15-lib.mjs).
//   node h15-prompt.mjs <file_id> G|P     prints one file's prompt (for checking; no run)
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { REPOS } from "../agent-pairs/x1.mjs";
import { namedCriteria, promptG, promptP } from "./h15-lib.mjs";
import { appModules, DATA } from "./h15-io.mjs";

/** The combined record fixPrompt reads (src/feedback/score.ts FileOutcome). */
export const outcomeOf = (f) => ({ path: f.path, status: "scored", score: f.score, lines: f.engineLines, criteria: f.criteria, issues: f.issues, castLines: f.castLines });

/** { text, named } for a selected file (an entry of files.json) and prompt "G" or "P". */
export async function promptFor(f, which) {
  const finish = REPOS[f.repo].finish;
  if (which === "G") return { text: promptG(f.path, finish), named: [] };
  const { fixPrompt, CRITERION_NAMES } = await appModules();
  const fix = fixPrompt([outcomeOf(f)], "lowest");
  if (!fix) throw new Error(`fixPrompt returned nothing for ${f.path}`);
  return { text: promptP(fix, finish), named: namedCriteria(fix, CRITERION_NAMES) };
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const [id, which] = process.argv.slice(2);
  const files = JSON.parse(readFileSync(join(DATA, "files.json"), "utf8"));
  const f = files.find((x) => x.file_id === id);
  if (!f || !["G", "P"].includes(which)) throw new Error("usage: node h15-prompt.mjs <file_id> G|P");
  console.log((await promptFor(f, which)).text);
}
