// Prints E2's task split (seed 20261213, 15 dev tasks) as JSON, so T1 uses exactly the same tasks.
//   node t1-split.mjs > /dev/stdout
import { readFileSync } from "node:fs";
import { parseCsv } from "../validity-study/csv.mjs";
import { splitTasks, v6Scored } from "./e2-score.mjs";

const runs = parseCsv(readFileSync(new URL("./v6-runs.csv", import.meta.url), "utf8"));
const scored = v6Scored(readFileSync(new URL("./v6-scores.jsonl", import.meta.url), "utf8"));
const { dev, test } = splitTasks(runs, scored);
console.log(JSON.stringify({ dev: [...dev].sort(), test: [...test].sort() }));
