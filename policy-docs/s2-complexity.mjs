// S2 (PREREGISTRATION-S2.md): s1-complexity.mjs's measure over S2's run folders, same columns.
//   ANALYZER=../../analyzer-deploy node s2-complexity.mjs DATA > s2-complexity.csv
import { readdirSync, readFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { makeLinter, measure } from "../grader-validity/h23-measure.mjs";
import { filesUnder } from "./s1-complexity.mjs";

const MAX_BYTES = 400_000; // s1-complexity.mjs's
const CODE = /\.(ts|tsx|mts|cts|js|jsx|mjs|cjs)$/;
const csvCell = (v) => (/[",\n]/.test(String(v)) ? `"${String(v).replace(/"/g, '""')}"` : String(v));

const root = resolve(process.argv[2], "s2-runs");
const functionCounts = new Map();
const linter = await makeLinter(resolve(process.env.ANALYZER ?? "../../mergegrade-analyzer"), root, functionCounts);
console.log("task,arm,side,path,status,lines,functions,cc_sum,cc_max");
let n = 0;
for (const name of readdirSync(root).sort()) {
  const run = /^(.+)-(G|GT|N2|C2)$/.exec(name);
  if (!run) continue;
  for (const side of ["start", "end"]) {
    const dir = join(root, name, "files", side);
    for (const path of filesUnder(dir).filter((p) => CODE.test(p))) {
      const text = readFileSync(join(dir, path), "utf8");
      const out = text.length > MAX_BYTES ? { status: "too_large" } : await measure(linter, functionCounts, root, ++n, { path }, text).catch(() => ({ status: "parse_error" }));
      console.log([run[1], run[2], side, path, out.status, out.lines ?? "", out.functions ?? "", out.cc_sum ?? "", out.cc_max ?? ""].map(csvCell).join(","));
    }
  }
}
