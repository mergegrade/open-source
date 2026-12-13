// V2c Amendment 2: Aside prompt files for the first 600 refactor candidates plus V2's 40 audited
// items (unmarked), shuffled with seed 20261223, 40 a file. V2b's question and rules word for word.
//   node v2c-aside.mjs cut              v2c-candidates.csv → refactor rows cut to the first 600 (controls kept)
//   node v2c-aside.mjs prompts <data>   → v2c-label-items.csv (committed); <data>/aside/v2c-label-batchNN-prompt.md (not)
// Amendment 2a: the files go through the Aside CLI, one call per file, the text unchanged.
//   node v2c-aside.mjs run <data>       → <data>/aside/answers/batchNN.md (raw answer; a batch that does not parse is run once more)
//   node v2c-aside.mjs collect <data>   → v2c-labels.csv (item, label), the tables parsed without edits
import { spawnSync } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { formatCsv, parseCsv } from "../validity-study/csv.mjs";
import { rng } from "./sample.mjs";
import { HEADER } from "./v2b-label.mjs";
import { changeKey } from "./v2-score.mjs";
import { itemText, parseTable, sections } from "./v2c-label.mjs";
import { shuffled } from "./v2c-repos.mjs";

export const CANDIDATES = 600;
export const PER_FILE = 40;
// DT (DT-PREREGISTRATION.md) builds its own files with ASIDE_OUT=dt: its own seed and one added line.
const OUT = process.env.ASIDE_OUT ?? "v2c";
const SEED = OUT === "dt" ? 20261225 : 20261223;
export const DT_LINE = "Answer from the text only; do not use tools or search.";

const read = (f) => parseCsv(readFileSync(f, "utf8").replace(/\r\n/g, "\n"));

/** Keep the first `n` refactor rows in file order; every control row stays. */
export function cutRefactors(rows, n) {
  let seen = 0;
  return rows.filter((r) => r.group !== "refactor" || ++seen <= n);
}

/** V2b's header, with only the study name in its title changed. */
export const header = (n, total, out = OUT) => {
  const h = HEADER(n, total).replace("# V2b labels,", `# ${out === "dt" ? "DT" : "V2c"} labels,`);
  return out === "dt" ? `${h.trimEnd()}\n\n${DT_LINE}\n` : h;
};

/** A V2b item section renumbered. */
export const renumber = (section, item) => section.replace(/^## Item \d+/, `## Item ${item}`);

if (import.meta.url === `file://${process.argv[1]}`) {
  const [step, data] = process.argv.slice(2);
  if (step === "cut") {
    const rows = read(`${OUT}-candidates.csv`);
    const kept = cutRefactors(rows, CANDIDATES);
    writeFileSync(`${OUT}-candidates.csv`, formatCsv(kept));
    console.log(`refactors ${kept.filter((r) => r.group === "refactor").length} (of ${rows.filter((r) => r.group === "refactor").length}), controls ${kept.filter((r) => r.group === "control").length}`);
  } else if (step === "prompts") {
    if (existsSync(`${OUT}-label-items.csv`)) throw new Error(`${OUT}-label-items.csv exists`);
    const diffs = new Map(readFileSync(join(data, "diffs.jsonl"), "utf8").trim().split("\n").map((l) => JSON.parse(l)).map((d) => [d.key, d.diff]));
    const refactors = read(`${OUT}-candidates.csv`).filter((r) => r.group === "refactor");
    if (refactors.length !== CANDIDATES) throw new Error(`${refactors.length} refactor candidates, expected ${CANDIDATES}`);
    // V2's audited items, with the text Aside saw in V2b.
    const text = new Map();
    for (let b = 1; b <= 6; b++) for (const [k, v] of sections(readFileSync(`v2b-label-batch${b}-prompt.md`, "utf8"))) text.set(k, v);
    const audited = read("v2b-items.csv").filter((it) => it.audited === "1" || it.audited === "true" || it.audited === "yes");
    if (audited.length !== 40) throw new Error(`${audited.length} audited items, expected 40`);
    const pool = [
      ...refactors.map((r) => ({ repo: r.repo, sha: r.sha, path: r.path, body: (item) => itemText({ ...r, item }, diffs.get(changeKey(r))) })),
      ...audited.map((it) => ({ repo: it.repo, sha: it.sha, path: it.path, body: (item) => renumber(text.get(it.item), item) })),
    ];
    if (pool.some((p) => p.body(1) === undefined || p.body(1).includes("undefined\n```"))) throw new Error("an item has no diff");
    const order = shuffled(pool, rng(SEED));
    const items = order.map((p, i) => ({ item: i + 1, repo: p.repo, commit: p.sha, path: p.path, batch: Math.floor(i / PER_FILE) + 1 }));
    const dir = join(data, "aside");
    mkdirSync(dir, { recursive: true });
    for (let b = 1; b <= Math.ceil(order.length / PER_FILE); b++) {
      const slice = order.slice((b - 1) * PER_FILE, b * PER_FILE);
      const body = slice.map((p, i) => p.body((b - 1) * PER_FILE + i + 1));
      writeFileSync(join(dir, `${OUT}-label-batch${String(b).padStart(2, "0")}-prompt.md`), [header(b, slice.length), ...body].join("\n"));
    }
    writeFileSync(`${OUT}-label-items.csv`, formatCsv(items));
    console.log(`${items.length} items in ${Math.ceil(items.length / PER_FILE)} files → ${dir}`);
  } else if (step === "run" || step === "collect") {
    const dir = join(data, "aside");
    mkdirSync(join(dir, "answers"), { recursive: true });
    const items = read(`${OUT}-label-items.csv`);
    const batches = [...new Set(items.map((it) => it.batch))];
    const nn = (b) => String(b).padStart(2, "0");
    const answer = (b) => join(dir, "answers", `batch${nn(b)}.md`);
    const asked = (b) => items.filter((it) => it.batch === b).map((it) => it.item);
    const parses = (b) => {
      try {
        return existsSync(answer(b)) ? parseTable(readFileSync(answer(b), "utf8"), asked(b)).labels : null;
      } catch {
        return null;
      }
    };
    if (step === "run") {
      for (const b of batches) {
        if (parses(b)) continue;
        for (let attempt = 1; attempt <= 2; attempt++) {
          const t = Date.now();
          const r = spawnSync("aside", ["exec", "--agent", "claude-code", "--title", `${OUT === "dt" ? "DT" : "V2c"} labels batch ${nn(b)}`, "--timeout", "30m", readFileSync(join(dir, `${OUT}-label-batch${nn(b)}-prompt.md`), "utf8")], { encoding: "utf8", maxBuffer: 64 << 20 });
          writeFileSync(answer(b), r.stdout ?? "");
          writeFileSync(answer(b).replace(/\.md$/, `.attempt${attempt}.err`), r.stderr ?? "");
          const ok = parses(b);
          console.log(`${new Date().toISOString()} batch ${nn(b)} attempt ${attempt}: exit ${r.status}, ${ok ? `parsed, Y ${[...ok.values()].filter((v) => v === "Y").length}/${ok.size}` : "did not parse"}, ${Math.round((Date.now() - t) / 1000)} s`);
          if (ok) break;
          if (attempt === 2) throw new Error(`batch ${nn(b)} failed twice: V2c waits (Amendment 2a)`);
        }
      }
      console.log("all batches answered");
    } else {
      const rows = [];
      for (const b of batches) {
        const labels = parses(b);
        if (!labels) throw new Error(`batch ${nn(b)} has no parsed answer`);
        for (const item of asked(b)) rows.push({ item, label: labels.get(item) });
      }
      writeFileSync(`${OUT}-labels.csv`, formatCsv(rows));
      console.log(`${rows.length} labels, Y ${rows.filter((r) => r.label === "Y").length}`);
    }
  } else throw new Error("usage: node v2c-aside.mjs cut | prompts <data> | run <data> | collect <data>");
}
