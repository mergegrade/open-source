// S2 (PREREGISTRATION-S2.md, "The export comparison"): mergegrade-analyzer's keptSurface, unchanged,
// over the cleanups of S1 or S2. Writes s2-kept.csv: the rows of the set asked for are written anew,
// the other set's stay.
//   ANALYZER=<mergegrade-analyzer at bc436b9> node s2-kept.mjs s1|s2
// Base = the task's base commit, head = that commit with cleanup.patch applied, both in a scratch
// repository that borrows the objects of the local clone (git alternates), so nothing is fetched:
// the clone holds every object of its bases, and keptSurface fetches only in a partial clone.
import { execFileSync } from "node:child_process";
import { existsSync, mkdtempSync, rmSync, statSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { DATA, HERE, cloneOf, git, log, readCsv } from "./r5-run.mjs";
import { toCsv } from "./r5-lib.mjs";
import { KEPT_COLUMNS, keptCells } from "./s2-lib.mjs";

const COMMIT = "bc436b9";
const SETS = { s1: { folder: "s1-runs", arms: ["C", "E"] }, s2: { folder: "s2-runs", arms: ["G", "GT", "C2"] } };

async function compare(keptSurface, task, patch) {
  const dir = mkdtempSync(join(tmpdir(), "s2-kept-"));
  try {
    git(dir, "init", "-q");
    writeFileSync(join(dir, ".git/objects/info/alternates"), `${join(cloneOf(task.repo), ".git/objects")}\n`);
    git(dir, "read-tree", task.base);
    execFileSync("git", ["apply", "--cached", "--whitespace=nowarn", patch], { cwd: dir });
    const tree = git(dir, "write-tree").trim();
    const head = git(dir, "-c", "user.name=s2", "-c", "user.email=s2@localhost", "commit-tree", tree, "-m", "cleanup").trim();
    const paths = git(dir, "diff", "--name-only", "--no-renames", "-z", task.base, head).split("\0").filter(Boolean);
    return keptCells(await keptSurface(dir, { headRev: head, baseSha: task.base, paths }));
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
}

async function main(set) {
  const analyzer = resolve(process.env.ANALYZER ?? "../../mergegrade-analyzer");
  if (!git(analyzer, "rev-parse", "HEAD").startsWith(COMMIT) || git(analyzer, "status", "--porcelain", "--untracked-files=no").trim()) throw new Error(`${analyzer} is not a clean ${COMMIT}`);
  const { keptSurface } = await import(join(analyzer, "src/kept.mjs"));
  // A cleanup whose session did not finish left half a change and no state: it is not compared (S1's U01 E).
  const unfinished = new Set(readCsv(`${set}-runs.csv`).filter((r) => r.status === "cleanup_error").map((r) => `${r.task}-${r.arm}`));
  const rows = [];
  for (const task of readCsv("s1-tasks.csv")) {
    for (const arm of SETS[set].arms) {
      const patch = join(DATA, SETS[set].folder, `${task.task}-${arm}`, "cleanup.patch");
      if (unfinished.has(`${task.task}-${arm}`) || !existsSync(patch) || !statSync(patch).size) continue;
      const cells = await compare(keptSurface, task, patch).catch((err) => (log(task.task, arm, "error:", String(err.message).slice(0, 200)), { status: "error" }));
      rows.push({ set, task: task.task, arm, ...cells });
    }
  }
  const others = existsSync(join(HERE, "s2-kept.csv")) ? readCsv("s2-kept.csv").filter((r) => r.set !== set) : [];
  writeFileSync(join(HERE, "s2-kept.csv"), toCsv([...others, ...rows].sort((a, b) => (a.set < b.set ? -1 : a.set > b.set ? 1 : 0)), KEPT_COLUMNS));
  log(`${set}: ${rows.length} cleanups, ${rows.filter((r) => r.status === "ok").length} compared`);
}

if (!Object.hasOwn(SETS, process.argv[2] ?? "")) {
  console.error("usage: node s2-kept.mjs s1|s2");
  process.exit(2);
}
await main(process.argv[2]);
