// V3 Amendment 1 step: map each labelled class in data-v3/labels.csv to its source file and turn
// the "overall" probability vector into an ordered level. Writes v3-files.csv (file, project,
// source; committed) and data-v3/v3-labels.csv (file, expert; not committed: the dataset has no
// stated licence, so its labels are not redistributed). Requests no score.
//   node v3-files.mjs [data-v3]
import { existsSync, readdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { join, relative } from "node:path";
import { formatCsv, parseCsv } from "../validity-study/csv.mjs";

/** "{0.1,0.7,0.2,1.2e-008}" (or with [ ]) → 3 − argmax: Class0 is "agree, maintainable", so higher = more maintainable. */
export function level(vector) {
  const p = String(vector).replace(/[[\]{}\s]/g, "").split(",").map(Number);
  if (p.length !== 4 || p.some((x) => !Number.isFinite(x))) throw new Error("bad label vector (value not printed)");
  return 3 - p.indexOf(Math.max(...p));
}

function javaFiles(dir, out = []) {
  for (const name of readdirSync(dir)) {
    const p = join(dir, name);
    if (statSync(p).isDirectory()) javaFiles(p, out);
    else if (name.endsWith(".java")) out.push(p);
  }
  return out;
}

/** The project's sourcefiles folder, matching the project name case-insensitively. */
function projectRoot(data, project) {
  const dir = readdirSync(data).find((d) => d.toLowerCase() === project.toLowerCase() && statSync(join(data, d)).isDirectory());
  if (!dir) throw new Error(`no folder for project ${project}`);
  return join(data, dir, dir, "sourcefiles");
}

/** Source for a labelled class: its path if it exists under the project, else the one file ending in package/Class.java. */
export function locate(root, row, all) {
  // path is a Windows path relative to the project folder: aoi\sourcefiles\HelpPlugin\src\X.java
  const clean = String(row.path ?? "").replace(/\\/g, "/").replace(/^\/+/, "");
  for (const p of [join(root, "..", "..", clean), join(root, clean), join(root, "..", clean)]) if (clean && existsSync(p) && statSync(p).isFile()) return p;
  const tail = `/${String(row.packageandclass).replace(/\$.*$/, "").replace(/\./g, "/")}.java`;
  const hits = all.filter((f) => f.endsWith(tail));
  if (hits.length !== 1) throw new Error(`${row.projectname} ${row.packageandclass}: ${hits.length} candidate files`);
  return hits[0];
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const data = process.argv[2] ?? "data-v3";
  // labels.csv uses CRLF line ends, which ../validity-study/csv.mjs does not strip.
  const rows = parseCsv(readFileSync(join(data, "labels.csv"), "utf8").replace(/\r\n/g, "\n"));
  const cache = new Map();
  const files = [];
  const labels = [];
  for (const [i, r] of rows.entries()) {
    const root = projectRoot(data, r.projectname);
    if (!cache.has(root)) cache.set(root, javaFiles(root));
    const src = locate(root, r, cache.get(root));
    const file = `c${String(i + 1).padStart(3, "0")}`;
    files.push({ file, project: r.projectname, source: relative(data, src) });
    let expert;
    try {
      expert = level(r.overall);
    } catch (e) {
      throw new Error(`row ${i + 1}: ${e.message}`);
    }
    labels.push({ file, expert });
  }
  writeFileSync("v3-files.csv", formatCsv(files));
  writeFileSync(join(data, "v3-labels.csv"), formatCsv(labels));
  console.log(`${files.length} classes located; ${new Set(files.map((f) => f.source)).size} distinct files`);
}
