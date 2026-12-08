// A history-free snapshot of one side of a main pair, for writing and trying tasks by hand.
//   node snap.mjs <pair id> <clean|messy> <dest dir>
import { StudyError } from "./errors.mjs";
import { snapshot } from "./harness.mjs";
import { runIfMain } from "./main.mjs";
import { overridesFor } from "./trial.mjs";
import { MAIN_PAIRS } from "./x1.mjs";

runIfMain(import.meta.url, async () => {
  const [id, side, dest] = process.argv.slice(2);
  const pair = MAIN_PAIRS.find((p) => p.id === id);
  if (!pair || !["clean", "messy"].includes(side) || !dest) throw new StudyError("-", "usage: node snap.mjs <pair id> <clean|messy> <dest dir>");
  snapshot(pair, dest, overridesFor(pair, side));
  console.log(`${dest}: ${pair.repo} ${pair.base.slice(0, 7)}, ${side} side of ${pair.path}`);
});
