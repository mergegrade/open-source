// H15/H16 structural rule (H15-PREREGISTRATION.md, "structural"), from a run's files before and after,
// whatever its validity: (1) extract function, (2) extract module, (3) flatten. Measures come from
// mergegrade-analyzer 7b5ffd1's own ESLint rules at threshold 0 (h15-io.mjs measures()).
//   node h15-structural.mjs <run folder>   recomputes one run from its saved before/ and after/ copies
//                                           and run.json (target path, created files)
import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { importedCreated, SOURCE_EXT, structural } from "./h15-lib.mjs";
import { measures } from "./h15-io.mjs";

/** The rule for one run. `dir` is a folder to lint in (any folder; config is the analyzer's),
 *  `beforeText` the target before, `afterText` the target after (null when gone), `created`
 *  { path: text } of the files the run added. */
export async function structuralOf({ dir, path, beforeText, afterText, created }) {
  const before = await measures(dir, path, beforeText);
  const after = afterText == null ? null : await measures(dir, path, afterText);
  let createdFunctions = 0;
  for (const [p, text] of Object.entries(created)) if (SOURCE_EXT.test(p) && !p.endsWith(".d.ts")) createdFunctions += (await measures(dir, p, text))?.functions ?? 0;
  const imported = importedCreated(path, afterText, Object.keys(created));
  if (!before) return { error: "target before does not parse", before, after, createdFunctions, imported, extractFunction: false, extractModule: imported.length > 0, flatten: false, any: imported.length > 0 };
  return { before, after, createdFunctions, imported, ...structural({ before, after, createdFunctions, imported }) };
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const runDir = process.argv[2];
  const run = JSON.parse(readFileSync(join(runDir, "run.json"), "utf8"));
  const read = (side, p) => (existsSync(join(runDir, side, p)) ? readFileSync(join(runDir, side, p), "utf8") : null);
  const created = Object.fromEntries(run.created.map((p) => [p, read("after", p)]).filter(([, t]) => t != null));
  console.log(JSON.stringify(await structuralOf({ dir: runDir, path: run.path, beforeText: read("before", run.path), afterText: read("after", run.path), created })));
}
