// V2c step 3 (V2C-PREREGISTRATION.md): label refactor candidates Y or N with `claude -p` (Claude Opus
// 5.5, 20 items a call, no tools, no settings, no session, an empty folder), using V2b's prompt
// unchanged. The labeller sees the subject, the path and one file's diff: no score, no label.
//   node v2c-label.mjs check          V2b's 239 items again → v2c-check-labels.csv, v2c-check.md (gate: ≥ 85%)
//   node v2c-label.mjs items <data>   every V2c refactor candidate in seeded order → v2c-items.csv
//   node v2c-label.mjs label <data>   → v2c-labels.csv (only after the check passed)
//   node v2c-label.mjs spot <data>    40 items for Aside → v2c-spot.csv, <data>/v2c-spot-prompt.md
// Amendment 1 (the check failed): V2b's items split into a tuning half and a test half; the wording is
// revised on the tuning half only, frozen, then tested once on the test half.
//   node v2c-label.mjs split          → v2c-split.csv (item, half), before any new wording runs
//   node v2c-label.mjs tune <N>       wording v2c-label-v<N>.md on the tuning half → v2c-tune-v<N>-labels.csv, v2c-tune.md
//   node v2c-label.mjs freeze         the best version → v2c-label-frozen.md
//   node v2c-label.mjs test           the frozen wording on the test half, once → v2c-test-labels.csv, v2c-test.md
// A wording file is V2b's header with {batch} and {total} where the batch number and size go.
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
async function labelAll(items, textOf, out, reasonsFile, header = HEADER) {
  const done = new Set(existsSync(out) ? read(out).map((r) => r.item) : []);
  const batches = [];
  for (let i = 0; i < items.length; i += PER_CALL) batches.push({ n: i / PER_CALL + 1, items: items.slice(i, i + PER_CALL) });
  const todo = batches.filter((b) => !b.items.every((it) => done.has(it.item)));
  const cwd = mkdtempSync(join(tmpdir(), "v2c-label-"));
  console.log(`${todo.length} of ${batches.length} calls to make`);
  const worker = async () => {
    for (let b = todo.shift(); b; b = todo.shift()) {
      const prompt = [header(b.n, b.items.length), ...b.items.map(textOf)].join("\n");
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
  if (!/labeller used/.test(readFileSync("v2c-test.md", "utf8"))) throw new Error("the frozen labeller did not pass its test");
  const diffs = diffsOf(data);
  await labelAll(read("v2c-items.csv"), (it) => itemText(it, diffs.get(changeKey(it))), "v2c-labels.csv", join(data, "label-reasons.jsonl"), wording("v2c-label-frozen.md"));
}

// ---- Amendment 1 -------------------------------------------------------------------------------

const SPLIT_SEED = 20261222;

/** Within each Aside label, the first half (rounded up) of a seeded order tunes and the rest tests. */
export function split(items, aside, random) {
  const out = [];
  for (const v of ["Y", "N"]) {
    const group = shuffled(items.filter((it) => aside.get(it.item) === v), random);
    const tune = Math.ceil(group.length / 2);
    group.forEach((it, i) => out.push({ item: it.item, half: i < tune ? "tune" : "test" }));
  }
  return out.sort((a, b) => Number(a.item) - Number(b.item));
}

/** A wording file as a header function. */
export function wording(file) {
  const text = readFileSync(file, "utf8");
  if (!text.includes("{batch}") || !text.includes("{total}")) throw new Error(`${file} needs {batch} and {total}`);
  return (n, total) => text.replaceAll("{batch}", String(n)).replaceAll("{total}", String(total));
}

function v2bTexts() {
  const text = new Map();
  for (let b = 1; b <= 6; b++) for (const [k, v] of sections(readFileSync(`v2b-label-batch${b}-prompt.md`, "utf8"))) text.set(k, v);
  return text;
}

const half = (h) => {
  const keep = new Set(read("v2c-split.csv").filter((r) => r.half === h).map((r) => r.item));
  return read("v2b-items.csv").filter((it) => keep.has(it.item));
};

function writeSplit() {
  if (existsSync("v2c-split.csv")) throw new Error("v2c-split.csv exists");
  const rows = split(read("v2b-items.csv"), asMap(read("v2b-labels.csv")), rng(SPLIT_SEED));
  writeFileSync("v2c-split.csv", formatCsv(rows));
  console.log(`tune ${rows.filter((r) => r.half === "tune").length}, test ${rows.filter((r) => r.half === "test").length}`);
}

/** Agreement of a label file with Aside on its items, as one line. */
function agreementLine(name, file) {
  const mine = asMap(read(file));
  const aside = new Map([...asMap(read("v2b-labels.csv"))].filter(([k]) => mine.has(k)));
  const a = agreement(aside, mine);
  return { a, k: kappa(aside, mine), text: `| ${name} | ${a.same}/${a.n} | ${(a.share * 100).toFixed(1)}% | ${kappa(aside, mine).toFixed(2)} |` };
}

async function tune(data, version) {
  if (!/^[123]$/.test(version)) throw new Error("versions 1 to 3 only");
  const out = `v2c-tune-v${version}-labels.csv`;
  const text = v2bTexts();
  await labelAll(half("tune"), (it) => text.get(it.item), out, join(data, `tune-v${version}-reasons.jsonl`), wording(`v2c-label-v${version}.md`));
  const lines = [1, 2, 3].filter((v) => existsSync(`v2c-tune-v${v}-labels.csv`)).map((v) => agreementLine(`v${v}`, `v2c-tune-v${v}-labels.csv`).text);
  const md = ["# V2c Amendment 1: wording versions on the tuning half (120 of V2b's items)", "", "| version | agree | share | kappa |", "|---|---|---|---|", ...lines, ""].join("\n");
  writeFileSync("v2c-tune.md", md);
  console.log(md);
}

function freeze() {
  if (existsSync("v2c-label-frozen.md")) throw new Error("already frozen");
  const scored = [1, 2, 3].filter((v) => existsSync(`v2c-tune-v${v}-labels.csv`)).map((v) => ({ v, share: agreementLine("", `v2c-tune-v${v}-labels.csv`).a.share }));
  const best = scored.reduce((b, x) => (x.share >= b.share ? x : b));
  writeFileSync("v2c-label-frozen.md", readFileSync(`v2c-label-v${best.v}.md`, "utf8"));
  appendFileSync("v2c-tune.md", `\nFrozen: v${best.v} (highest tuning agreement; ties go to the later version).\n`);
  console.log(`frozen: v${best.v}`);
}

async function test(data) {
  if (existsSync("v2c-test-labels.csv")) throw new Error("the test half is labelled once only");
  const text = v2bTexts();
  const items = half("test");
  await labelAll(items, (it) => text.get(it.item), "v2c-test-labels.csv", join(data, "test-reasons.jsonl"), wording("v2c-label-frozen.md"));
  const t = agreementLine("test half", "v2c-test-labels.csv");
  // Descriptive: the 40 items an independent reviewer audited in V2, whichever half they are in.
  const audit = new Map(parseCsv(readFileSync("v2-audit-result.csv", "utf8").replace(/\r\n/g, "\n")).map((r) => [`${r.repo}@${r.sha}:${r.path}`, r.label.trim().toUpperCase()]));
  const frozen = readFileSync("v2c-tune.md", "utf8").match(/Frozen: v(\d)/)[1];
  const labelled = new Map([...asMap(read(`v2c-tune-v${frozen}-labels.csv`)), ...asMap(read("v2c-test-labels.csv"))]);
  const audited = read("v2b-items.csv").filter((it) => audit.has(changeKey(it)));
  const agreeAudit = audited.filter((it) => labelled.get(it.item) === audit.get(changeKey(it))).length;
  const md = [
    "# V2c Amendment 1: the frozen labeller on the test half (once)",
    "",
    "| set | agree | share | kappa |",
    "|---|---|---|---|",
    t.text,
    "",
    `- **${t.a.share >= AGREEMENT ? "labeller used" : "below the threshold: V2c stops"}** (threshold ${AGREEMENT * 100}%).`,
    `- Descriptive: agreement with V2's independent audit on its 40 items (tuning-half items labelled by the frozen version during tuning): ${agreeAudit}/${audited.length}.`,
    "",
  ].join("\n");
  writeFileSync("v2c-test.md", md);
  console.log(md);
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
  const steps = { check, items: writeItems, label, spot, split: writeSplit, freeze, test };
  if (step === "tune") await tune(DATA_DEFAULT, process.argv[3]);
  else if (steps[step]) await steps[step](data);
  else throw new Error("usage: node v2c-label.mjs check|split|tune <N>|freeze|test|items|label|spot [data dir]");
}
