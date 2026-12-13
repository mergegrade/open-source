// V2c step 3 (V2C-PREREGISTRATION.md): label refactor candidates Y or N with `claude -p` (Claude Opus
// 5.5, 20 items a call, no tools, no settings, no session, an empty folder), using V2b's prompt
// unchanged. The labeller sees the subject, the path and one file's diff: no score, no label.
//   node v2c-label.mjs check          V2b's 239 items again → v2c-check-labels.csv, v2c-check.md (gate: ≥ 85%)
//   node v2c-label.mjs items <data>   every V2c refactor candidate in seeded order → v2c-items.csv
//   node v2c-label.mjs label <data>   → v2c-labels.csv (only after the check passed)
//   node v2c-label.mjs spot <data>    40 items for Aside → v2c-spot.csv, <data>/v2c-spot-prompt.md
// Resumable by batch. One-line reasons go to the data folder only.
import { spawn } from "node:child_process";
import { appendFileSync, existsSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { formatCsv, parseCsv } from "../validity-study/csv.mjs";
import { rng } from "./sample.mjs";
import { cut, HEADER } from "./v2b-label.mjs";
import { changeKey } from "./v2-score.mjs";
import { shuffled } from "./v2c-repos.mjs";

const SEED = 20261221;
export const PER_CALL = 20;
export const AGREEMENT = 0.85;
const PARALLEL = 3;
const MODEL = "claude-opus-5-5";
const ARGS = ["-p", "--model", MODEL, "--no-session-persistence", "--tools", "", "--restricted", "--setting-sources", "", "--strict-mcp-config", "--mcp-config", '{"mcpServers":{}}', "--output-format", "json"];
const DATA_DEFAULT = join(process.env.HOME, "Programming", "v2c-data");

const read = (f) => parseCsv(readFileSync(f, "utf8"));
export const itemText = (it, diff) => `## Item ${it.item}\n\nCommit subject: ${it.subject}\nFile: \`${it.path}\` (${it.repo})\n\n\`\`\`diff\n${cut(diff)}\n\`\`\`\n`;

/** The item sections of a V2b prompt file, by item number, exactly as Aside saw them. */
export function sections(text) {
  const out = new Map();
  const parts = text.split(/^## Item (\d+)\n\nCommit subject: /m);
  for (let i = 1; i < parts.length; i += 2) out.set(parts[i], `## Item ${parts[i]}\n\nCommit subject: ${parts[i + 1].trimEnd()}\n`);
  return out;
}

/** The answer table as a map from item to Y or N; throws unless every asked item is answered once. */
export function parseTable(text, asked) {
  const out = new Map();
  const reasons = new Map();
  for (const line of text.split("\n")) {
    const m = line.match(/^\s*\|\s*(\d+)\s*\|\s*\**([YN])\**\s*\|(.*?)\|?\s*$/i);
    if (!m) continue;
    if (out.has(m[1])) throw new Error(`item ${m[1]} answered twice`);
    out.set(m[1], m[2].toUpperCase());
    reasons.set(m[1], m[3].trim());
  }
  const missing = asked.filter((a) => !out.has(a));
  if (missing.length || out.size !== asked.length) throw new Error(`answers do not match the items (missing ${missing.join(" ") || "none"}, ${out.size} answers)`);
  return { labels: out, reasons };
}

export const agreement = (a, b) => {
  const keys = [...a.keys()];
  const same = keys.filter((k) => a.get(k) === b.get(k)).length;
  return { n: keys.length, same, share: same / keys.length };
};

/** Cohen's kappa of two Y/N label maps on the same items. */
export function kappa(a, b) {
  const { n, same } = agreement(a, b);
  const yes = (m) => [...m.values()].filter((v) => v === "Y").length / n;
  const expected = yes(a) * yes(b) + (1 - yes(a)) * (1 - yes(b));
  return (same / n - expected) / (1 - expected);
}

function ask(prompt, cwd) {
  return new Promise((resolve, reject) => {
    const p = spawn("claude", ARGS, { cwd, stdio: ["pipe", "pipe", "pipe"] });
    const timer = setTimeout(() => p.kill(), 15 * 60000);
    let out = "";
    p.stdout.on("data", (d) => (out += d));
    p.stderr.resume();
    p.on("error", reject);
    p.on("close", () => {
      clearTimeout(timer);
      try {
        const r = JSON.parse(out);
        if (r.is_error) throw new Error(String(r.result).slice(0, 200));
        const models = Object.keys(r.modelUsage ?? {});
        resolve({ text: r.result ?? "", models });
      } catch (err) {
        reject(new Error(`claude -p: ${err.message}`));
      }
    });
    p.stdin.on("error", () => {});
    p.stdin.end(prompt);
  });
}

/** Label every item not yet in `out`, a batch at a time. */
async function labelAll(items, textOf, out, reasonsFile) {
  const done = new Set(existsSync(out) ? read(out).map((r) => r.item) : []);
  const batches = [];
  for (let i = 0; i < items.length; i += PER_CALL) batches.push({ n: i / PER_CALL + 1, items: items.slice(i, i + PER_CALL) });
  const todo = batches.filter((b) => !b.items.every((it) => done.has(it.item)));
  const cwd = mkdtempSync(join(tmpdir(), "v2c-label-"));
  console.log(`${todo.length} of ${batches.length} calls to make`);
  const worker = async () => {
    for (let b = todo.shift(); b; b = todo.shift()) {
      const prompt = [HEADER(b.n, b.items.length), ...b.items.map(textOf)].join("\n");
      for (let attempt = 1; ; attempt++) {
        try {
          const got = await ask(prompt, cwd);
          const { labels, reasons } = parseTable(got.text, b.items.map((it) => it.item));
          const text = formatCsv(b.items.map((it) => ({ item: it.item, label: labels.get(it.item) })));
          appendFileSync(out, existsSync(out) ? text.slice(text.indexOf("\n") + 1) : text);
          appendFileSync(reasonsFile, b.items.map((it) => `${JSON.stringify({ item: it.item, label: labels.get(it.item), reason: reasons.get(it.item), models: got.models })}\n`).join(""));
          console.log(`${new Date().toISOString()} batch ${b.n} ok, Y ${[...labels.values()].filter((v) => v === "Y").length}/${labels.size}`);
          break;
        } catch (err) {
          console.log(`${new Date().toISOString()} batch ${b.n} attempt ${attempt}: ${err.message}`);
          if (attempt >= 4) throw err;
          await new Promise((r) => setTimeout(r, 30000 * attempt));
        }
      }
    }
  };
  await Promise.all(Array.from({ length: PARALLEL }, worker));
}

const asMap = (rows) => new Map(rows.map((r) => [r.item, r.label.trim().toUpperCase()]));

async function check(data) {
  const items = read("v2b-items.csv");
  const text = new Map();
  for (let b = 1; b <= 6; b++) for (const [k, v] of sections(readFileSync(`v2b-label-batch${b}-prompt.md`, "utf8"))) text.set(k, v);
  const lost = items.filter((it) => !text.get(it.item)?.includes(it.path));
  if (lost.length) throw new Error(`no prompt text for items ${lost.map((it) => it.item).join(" ")}`);
  await labelAll(items, (it) => text.get(it.item), "v2c-check-labels.csv", join(data, "check-reasons.jsonl"));
  const mine = asMap(read("v2c-check-labels.csv"));
  const aside = asMap(read("v2b-labels.csv"));
  const a = agreement(aside, mine);
  const cell = (x, y) => [...aside].filter(([k, v]) => v === x && mine.get(k) === y).length;
  const md = [
    "# V2c labeller check: Claude Opus 5.5 against V2b's labels (Aside)",
    "",
    `- Agreement: ${a.same}/${a.n} (${(a.share * 100).toFixed(1)}%), threshold ${AGREEMENT * 100}% → **${a.share >= AGREEMENT ? "labeller used" : "below the threshold: V2c stops"}**.`,
    `- Cohen's kappa ${kappa(aside, mine).toFixed(2)}.`,
    `- Aside Y, Claude Y: ${cell("Y", "Y")}; Aside Y, Claude N: ${cell("Y", "N")}; Aside N, Claude Y: ${cell("N", "Y")}; Aside N, Claude N: ${cell("N", "N")}.`,
    "",
  ].join("\n");
  writeFileSync("v2c-check.md", md);
  console.log(md);
}

const diffsOf = (data) => new Map(readFileSync(join(data, "diffs.jsonl"), "utf8").trim().split("\n").map((l) => JSON.parse(l)).map((d) => [d.key, d.diff]));

function writeItems(data) {
  if (existsSync("v2c-items.csv")) throw new Error("v2c-items.csv exists");
  const refactors = read("v2c-candidates.csv").filter((r) => r.group === "refactor");
  const diffs = diffsOf(data);
  const missing = refactors.filter((r) => !diffs.get(changeKey(r)));
  if (missing.length) throw new Error(`${missing.length} candidates without a diff`);
  const rows = shuffled(refactors, rng(SEED)).map((r, i) => ({ item: i + 1, repo: r.repo, sha: r.sha, parent: r.parent, path: r.path, subject: r.subject }));
  writeFileSync("v2c-items.csv", formatCsv(rows));
  console.log(`${rows.length} items`);
}

async function label(data) {
  if (!/labeller used/.test(readFileSync("v2c-check.md", "utf8"))) throw new Error("the labeller check did not pass");
  const diffs = diffsOf(data);
  await labelAll(read("v2c-items.csv"), (it) => itemText(it, diffs.get(changeKey(it))), "v2c-labels.csv", join(data, "label-reasons.jsonl"));
}

function spot(data) {
  const items = read("v2c-items.csv");
  const labels = asMap(read("v2c-labels.csv"));
  const diffs = diffsOf(data);
  const random = rng(SEED);
  const draw = (v) => shuffled(items.filter((it) => labels.get(it.item) === v), random).slice(0, 20);
  const picked = shuffled([...draw("Y"), ...draw("N")], random);
  writeFileSync("v2c-spot.csv", formatCsv(picked.map((it) => ({ item: it.item }))));
  writeFileSync(join(data, "v2c-spot-prompt.md"), [HEADER(1, picked.length), ...picked.map((it) => itemText(it, diffs.get(changeKey(it))))].join("\n"));
  console.log(`${picked.length} items`);
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const [step, data = DATA_DEFAULT] = process.argv.slice(2);
  mkdirSync(data, { recursive: true });
  const steps = { check, items: writeItems, label, spot };
  if (!steps[step]) throw new Error("usage: node v2c-label.mjs check|items|label|spot [data dir]");
  await steps[step](data);
}
