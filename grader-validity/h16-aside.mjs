// H16 Amendment 1 (H16-AMENDMENT-1.md): Aside labels every one of the 120 runs as structural or not,
// blind, with the audit's question and format. Prompt and answer files stay in H15_DATA/h16-aside.
//   node h16-aside.mjs prompts   → H15_DATA/h16-aside/items.json, batchN-prompt.md (10 items a file)
//   node h16-aside.mjs run       one Aside CLI call per file (a file whose answer does not parse is run once more)
//   node h16-aside.mjs collect   → h16-aside.csv (file_id, prompt, aside; 1 = structural)
import { spawnSync } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { random } from "../agent-pairs/x1.mjs";
import { shuffle, toCsv } from "./h15-lib.mjs";
import { DATA } from "./h15-io.mjs";
import { header, itemText, parseAnswers, PER_FILE } from "./h15-audit.mjs";

export const SEED = 20261217;

/** All runs in one seeded order, numbered from 1. */
export function order(runs, seed = SEED) {
  const key = (r) => `${r.file_id}:${r.prompt}`;
  const sorted = [...runs].sort((a, b) => key(a).localeCompare(key(b)));
  return shuffle(sorted, random(seed)).map((r, i) => ({ item: i + 1, file_id: r.file_id, prompt: r.prompt, order: r.order }));
}

const dir = () => join(DATA, "h16-aside");
const readLines = (p) => readFileSync(p, "utf8").split("\n").filter(Boolean).map((l) => JSON.parse(l));
const runDirOf = (r) => join(DATA, "runs", `${String(r.order).padStart(3, "0")}-${r.file_id}-${r.prompt}`);
const batchOf = (item) => Math.ceil(item / PER_FILE);

if (import.meta.url === `file://${process.argv[1]}`) {
  const step = process.argv[2];
  mkdirSync(dir(), { recursive: true });
  const itemsPath = join(dir(), "items.json");
  if (step === "prompts") {
    if (existsSync(itemsPath)) throw new Error("items.json exists");
    const runs = readLines(join(DATA, "runs.jsonl"));
    if (runs.length !== 120) throw new Error(`${runs.length} runs, expected 120`);
    const items = order(runs);
    writeFileSync(itemsPath, JSON.stringify(items, null, 1));
    for (let b = 1; b <= batchOf(items.length); b++) {
      const slice = items.filter((it) => batchOf(it.item) === b);
      const body = slice.map((it) => itemText(it.item, readFileSync(join(runDirOf(it), "diff.patch"), "utf8")));
      writeFileSync(join(dir(), `batch${b}-prompt.md`), [header(b, slice.length), ...body].join(""));
    }
    console.log(`${items.length} items in ${batchOf(items.length)} files under ${dir()}`);
  } else if (step === "run" || step === "collect") {
    const items = JSON.parse(readFileSync(itemsPath, "utf8"));
    const batches = [...new Set(items.map((it) => batchOf(it.item)))];
    const answer = (b) => join(dir(), `batch${b}-answer.md`);
    const asked = (b) => items.filter((it) => batchOf(it.item) === b).map((it) => it.item);
    const parsed = (b) => (existsSync(answer(b)) ? parseAnswers(readFileSync(answer(b), "utf8"), asked(b)) : null);
    if (step === "run") {
      for (const b of batches) {
        if (parsed(b)) continue;
        for (let attempt = 1; attempt <= 2; attempt++) {
          const t = Date.now();
          const r = spawnSync("aside", ["exec", "--agent", "claude-code", "--title", `H16 amendment file ${b}`, "--timeout", "30m", readFileSync(join(dir(), `batch${b}-prompt.md`), "utf8")], { encoding: "utf8", maxBuffer: 64 << 20 });
          writeFileSync(answer(b), r.stdout ?? "");
          writeFileSync(join(dir(), `batch${b}-attempt${attempt}.err`), r.stderr ?? "");
          const ok = parsed(b);
          console.log(`${new Date().toISOString()} file ${b} attempt ${attempt}: exit ${r.status}, ${ok ? "parsed" : "did not parse"}, ${Math.round((Date.now() - t) / 1000)} s`);
          if (ok) break;
          if (attempt === 2) throw new Error(`file ${b} failed twice`);
        }
      }
    } else {
      const rows = [];
      for (const b of batches) {
        const a = parsed(b);
        if (!a) throw new Error(`file ${b} has no parsed answer`);
        for (const it of items.filter((x) => batchOf(x.item) === b)) rows.push({ file_id: it.file_id, prompt: it.prompt, aside: a.get(it.item) === "Y" ? 1 : 0 });
      }
      rows.sort((x, y) => `${x.file_id}:${x.prompt}`.localeCompare(`${y.file_id}:${y.prompt}`));
      writeFileSync("h16-aside.csv", toCsv(rows, ["file_id", "prompt", "aside"]));
      console.log(`${rows.length} labels, structural ${rows.filter((r) => r.aside === 1).length}`);
    }
  } else throw new Error("usage: node h16-aside.mjs prompts|run|collect");
}
