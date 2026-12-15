// S1 (PREREGISTRATION-S1.md): functions and cognitive complexity of the files each task run changed,
// at the state the run started from and at the state it left.
//   ANALYZER=../../mergegrade-analyzer node s1-complexity.mjs DATA > s1-complexity.csv
// Reads DATA/s1-runs/<task>-<arm>/files/start/<path> and .../files/end/<path> (the run script
// copies the changed source files there; a file the run created has no start copy). The measure is
// H23's: the analyzer's parser set-up with the function-counting rule and sonarjs cognitive
// complexity at threshold 0. Output: task,arm,side,path,status,lines,functions,cc_sum,cc_max.
// Numbers only, no source text.
import { existsSync, readdirSync, readFileSync, statSync } from "node:fs";
import { join, relative, resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { makeLinter, measure } from "../grader-validity/h23-measure.mjs";

const MAX_BYTES = 400_000;
const CODE = /\.(ts|tsx|mts|cts|js|jsx|mjs|cjs)$/;

/** Every file under `dir`, as paths relative to it, sorted. */
export function filesUnder(dir) {
  if (!existsSync(dir)) return [];
  const out = [];
  const walk = (d) => {
    for (const name of readdirSync(d).sort()) {
      const full = join(d, name);
      if (statSync(full).isDirectory()) walk(full);
      else out.push(relative(dir, full));
    }
  };
  walk(dir);
  return out;
}

/** "<task>-<arm>" folder names as { task, arm }; other names are skipped. */
export function runOf(name) {
  const m = /^(.+)-([NCE])$/.exec(name);
  return m ? { task: m[1], arm: m[2] } : null;
}

const csvCell = (v) => (/[",\n]/.test(String(v)) ? `"${String(v).replace(/"/g, '""')}"` : String(v));

async function main(data) {
  const analyzer = resolve(process.env.ANALYZER ?? "../../mergegrade-analyzer");
  const root = resolve(data, "s1-runs");
  const functionCounts = new Map();
  const linter = await makeLinter(analyzer, root, functionCounts);
  console.log("task,arm,side,path,status,lines,functions,cc_sum,cc_max");
  let n = 0;
  for (const name of readdirSync(root).sort()) {
    const run = runOf(name);
    if (!run) continue;
    for (const side of ["start", "end"]) {
      const dir = join(root, name, "files", side);
      for (const path of filesUnder(dir).filter((p) => CODE.test(p))) {
        const text = readFileSync(join(dir, path), "utf8");
        const out = text.length > MAX_BYTES ? { status: "too_large" } : await measure(linter, functionCounts, root, ++n, { path }, text).catch(() => ({ status: "parse_error" }));
        console.log([run.task, run.arm, side, path, out.status, out.lines ?? "", out.functions ?? "", out.cc_sum ?? "", out.cc_max ?? ""].map(csvCell).join(","));
      }
    }
  }
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? "").href) await main(process.argv[2]);
