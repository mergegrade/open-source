// H15/H16 audit of the structural rule (H15-PREREGISTRATION.md, "Audit of the structural rule"):
// 40 runs, 20 the rule calls structural and 20 it does not (seed 20261215; all of a class if it has
// fewer), labelled blind from their diffs by Aside. Items are shuffled together and show only the
// diff: no rule, prompt, band or score. Prompt files with code stay in H15_DATA/audit, outside the
// repository.
//   node h15-audit.mjs draw       → H15_DATA/audit/items.json and h15-audit-drawn.csv (file_id, prompt, rule, item)
//   node h15-audit.mjs prompts    → H15_DATA/audit/batchN-prompt.md, 10 items a file
//   node h15-audit.mjs run        one Aside CLI call per file (a file whose answer does not parse is run once more)
//   node h15-audit.mjs collect    → h15-audit.csv (file_id, prompt, rule, aside; 1 = structural) and the agreement
import { spawnSync } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { random } from "../agent-pairs/x1.mjs";
import { SEED, shuffle, toCsv } from "./h15-lib.mjs";
import { DATA } from "./h15-io.mjs";

export const PER_CLASS = 20;
export const PER_FILE = 10;
export const QUESTION =
  "does this change restructure the code, that is extract or merge functions, move code to another module or flatten control flow, beyond renaming, comments, types, formatting and deleting unused code?";
export const LAST_LINE = "Answer from the text only; do not use tools or search.";

/** 20 structural and 20 not, each class drawn from one seeded generator (structural first), then
 *  all 40 shuffled with it into the item order. Runs are { file_id, prompt, structural }. */
export function draw(runs, seed = SEED, n = PER_CLASS) {
  const next = random(seed);
  const key = (r) => `${r.file_id}:${r.prompt}`;
  const sorted = [...runs].sort((a, b) => key(a).localeCompare(key(b)));
  const yes = shuffle(sorted.filter((r) => Number(r.structural) === 1), next).slice(0, n);
  const no = shuffle(sorted.filter((r) => Number(r.structural) !== 1), next).slice(0, n);
  return shuffle([...yes, ...no], next).map((r, i) => ({ item: i + 1, file_id: r.file_id, prompt: r.prompt, rule: Number(r.structural) === 1 ? 1 : 0 }));
}

export const header = (b, n) => `# Code change labels, file ${b} (${n} items)

Each item below is one change to a source file, shown as a git diff (it may touch more than one file).
For each item answer one question: ${QUESTION}

Answer Y (yes, it restructures) or N (no). Reply with one Markdown table and nothing else, one row per
item, in this form:

| item | answer |
|---|---|
| 1 | Y |

${LAST_LINE}
`;

export const itemText = (item, diff) => `\n## Item ${item}\n\n\`\`\`diff\n${diff.trimEnd() || "(no change)"}\n\`\`\`\n`;

/** The answers in a reply: Map(item -> "Y"|"N") when every asked item has exactly one, else null. */
export function parseAnswers(text, asked) {
  const out = new Map();
  for (const m of text.matchAll(/^\|\s*(\d+)\s*\|\s*([YN])\s*\|\s*$/gm)) {
    const item = Number(m[1]);
    if (out.has(item)) return null;
    out.set(item, m[2]);
  }
  return asked.every((i) => out.has(i)) && out.size === asked.length ? out : null;
}

const dir = () => join(DATA, "audit");
const readLines = (p) => readFileSync(p, "utf8").split("\n").filter(Boolean).map((l) => JSON.parse(l));
const runDirOf = (r) => join(DATA, "runs", `${String(r.order).padStart(3, "0")}-${r.file_id}-${r.prompt}`);

if (import.meta.url === `file://${process.argv[1]}`) {
  const step = process.argv[2];
  mkdirSync(dir(), { recursive: true });
  const itemsPath = join(dir(), "items.json");
  const batchOf = (item) => Math.ceil(item / PER_FILE);
  if (step === "draw") {
    if (existsSync(itemsPath)) throw new Error("items.json exists");
    const runs = readLines(join(DATA, "runs.jsonl"));
    if (runs.length !== 120) throw new Error(`${runs.length} runs, expected 120`);
    const items = draw(runs).map((it) => ({ ...it, order: runs.find((r) => r.file_id === it.file_id && r.prompt === it.prompt).order }));
    writeFileSync(itemsPath, JSON.stringify(items, null, 1));
    writeFileSync("h15-audit-drawn.csv", toCsv(items, ["item", "file_id", "prompt", "rule"]));
    console.log(`drawn ${items.length}: rule structural ${items.filter((i) => i.rule === 1).length}, not ${items.filter((i) => i.rule === 0).length}`);
  } else if (step === "prompts") {
    const items = JSON.parse(readFileSync(itemsPath, "utf8"));
    for (let b = 1; b <= batchOf(items.length); b++) {
      const slice = items.filter((it) => batchOf(it.item) === b);
      const body = slice.map((it) => itemText(it.item, readFileSync(join(runDirOf(it), "diff.patch"), "utf8")));
      writeFileSync(join(dir(), `batch${b}-prompt.md`), [header(b, slice.length), ...body].join(""));
    }
    console.log(`${batchOf(items.length)} files in ${dir()}`);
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
          const r = spawnSync("aside", ["exec", "--agent", "claude-code", "--title", `H15 audit file ${b}`, "--timeout", "30m", readFileSync(join(dir(), `batch${b}-prompt.md`), "utf8")], { encoding: "utf8", maxBuffer: 64 << 20 });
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
        for (const it of items.filter((x) => batchOf(x.item) === b)) rows.push({ file_id: it.file_id, prompt: it.prompt, rule: it.rule, aside: a.get(it.item) === "Y" ? 1 : 0 });
      }
      writeFileSync("h15-audit.csv", toCsv(rows, ["file_id", "prompt", "rule", "aside"]));
      const agree = rows.filter((r) => r.rule === r.aside).length;
      console.log(`agreement ${agree}/${rows.length} = ${((100 * agree) / rows.length).toFixed(1)}%`);
    }
  } else throw new Error("usage: node h15-audit.mjs draw|prompts|run|collect");
}
