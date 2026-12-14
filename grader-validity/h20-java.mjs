// H20 V3 part (h20-PREREGISTRATION.md), run on the Mac where data-v3/ lives: per-method
// cognitive complexity of V3's 304 Java files with PMD 7.30.0, CognitiveComplexity at
// reportLevel 1 (methods not reported are 0).
//   PMD=../../mergegrade-analyzer/pmdlib/bin/pmd node h20-java.mjs data-v3
// Writes h20-v3-cc.csv (file id, status, cc_max, cc_excess, cc_total, methods reported):
// numbers only, no source text and no labels, so it may be committed.
import { readFileSync, writeFileSync, mkdtempSync } from "node:fs";
import { join, resolve } from "node:path";
import { tmpdir } from "node:os";
import { spawnSync } from "node:child_process";
import { pathToFileURL } from "node:url";
import { parseCsv } from "./h20-fetch.mjs";

const RULESET = `<?xml version="1.0"?>
<ruleset name="h20" xmlns="http://pmd.sourceforge.net/ruleset/2.0.0">
  <description>H20: every method's cognitive complexity.</description>
  <rule ref="category/java/design.xml/CognitiveComplexity">
    <properties><property name="reportLevel" value="1"/></properties>
  </rule>
</ruleset>`;

/** The value in PMD's message: "The method 'x' has a cognitive complexity of 23, current threshold is 1". */
export function ccFromPmd(description) {
  const m = /complexity of (\d+)/.exec(description);
  return m ? Number(m[1]) : null;
}

/** Per-file values from PMD's JSON report, keyed by absolute path. */
export function fileValues(report) {
  const byFile = new Map();
  for (const f of report.files ?? []) {
    const cc = (f.violations ?? []).map((v) => ccFromPmd(v.description)).filter((v) => v !== null);
    byFile.set(resolve(f.filename), cc);
  }
  const errors = new Set((report.processingErrors ?? []).map((e) => resolve(e.filename)));
  return { byFile, errors };
}

function main(dataDir) {
  const pmd = process.env.PMD ?? "../../mergegrade-analyzer/pmdlib/bin/pmd";
  const files = parseCsv(readFileSync("v3-files.csv", "utf8"));
  const work = mkdtempSync(join(tmpdir(), "h20-"));
  writeFileSync(join(work, "ruleset.xml"), RULESET);
  const abs = files.map((f) => resolve(dataDir, f.source));
  writeFileSync(join(work, "files.txt"), abs.join("\n"));
  // The analyzer's own flags (src/pmd.mjs): violations and parse errors do not fail the run.
  const report = join(work, "report.json");
  const args = ["check", "-R", join(work, "ruleset.xml"), "--file-list", join(work, "files.txt"), "-f", "json", "-r", report, "--no-cache", "--no-progress", "--no-fail-on-violation", "--no-fail-on-error"];
  const run = spawnSync(pmd, args, { encoding: "utf8", maxBuffer: 1 << 28 });
  if (run.status !== 0) throw new Error(`pmd exit ${run.status}: ${run.stderr}`);
  const { byFile, errors } = fileValues(JSON.parse(readFileSync(report, "utf8")));
  const rows = ["file,status,cc_max,cc_excess,cc_total,methods"];
  files.forEach((f, i) => {
    if (errors.has(abs[i])) return rows.push(`${f.file},parse_error,,,,`);
    const cc = byFile.get(abs[i]) ?? [];
    rows.push([f.file, "ok", Math.max(0, ...cc), cc.reduce((s, v) => s + Math.max(0, v - 15), 0), cc.reduce((s, v) => s + v, 0), cc.length].join(","));
  });
  writeFileSync("h20-v3-cc.csv", rows.join("\n") + "\n");
  console.error(`${files.length} files, ${errors.size} processing errors -> h20-v3-cc.csv`);
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? "").href) main(process.argv[2] ?? "data-v3");
