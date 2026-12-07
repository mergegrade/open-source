// Step 11: E1 reviews (PREREGISTRATION.md, "E1/E2/E5", "G2 and G3", "G2/G3 freeze"). Each version
// of each pair is reviewed on its own (a fresh request, nothing marking which version it is), the
// two versions of a pair in a seeded random order. Every call's cost goes to e1-cost.jsonl, and a
// call that would take the total past the US$150 cap is not made. Resumable: e1-reviews.jsonl.
//   node 11-e1-review.mjs --system clef --source g2 --set dev --limit 10 --prompt v1
//   node 11-e1-review.mjs --system claude --source g2 --set dev --limit 10 --prompt v1
// Clef runs through the local worker in e1-worker/ (`npx wrangler dev --remote --port 8799`).
// Claude reads ANTHROPIC_API_KEY from defect-study/.env (gitignored), never printed.
import { createHash } from "node:crypto";
import { existsSync, readFileSync } from "node:fs";
import { parseArgs } from "node:util";
import { runIfMain } from "../validity-study/main.mjs";
import { CLAUDE_SYSTEM_V1, CLAUDE_SYSTEM_V2, FINDINGS_SCHEMA, addedWindows, claudeUserMessage, clefFindings, clefRequest, costOf, reviewedFiles } from "./e1.mjs";
import { seededRandom } from "./e7.mjs";
import { shuffle } from "./g2.mjs";
import { appendLine, readLines } from "./io.mjs";

const CAP_USD = 150;
const SEED = 20261207;
const FROZEN = {
  "g2-pairs.jsonl": "a8997157c61e7ed941850fb9c5a3c735560fd3d096e2ea919e00cbfe4b99387c",
  "g3-pairs.jsonl": "8f2fe930ac5521f413bc7a4709ca7b0aee2cf0c50fa3eca194ae48fbf0c79438",
};
const CLAUDE_MODEL = "claude-opus-5-5";
const CLEF_URL = "http://localhost:8799";
const SYSTEM_PROMPTS = { v1: CLAUDE_SYSTEM_V1, v2: CLAUDE_SYSTEM_V2 };
/** Clef's yes threshold per prompt version (v2's is set from dev, recorded in runs/2026-12-07-e1.md). */
const CLEF_THRESHOLD = { v1: 0.5, v2: 0.5, v3: 0.5 };

/** The frozen pair files, refusing any that changed since the freeze. */
export function frozenPairs(file) {
  const hash = createHash("sha256").update(readFileSync(file)).digest("hex");
  if (hash !== FROZEN[file]) throw new Error(`${file} does not match its frozen hash: stop (PREREGISTRATION.md, "G2/G3 freeze")`);
  return readFileSync(file, "utf8").trim().split("\n").map((l) => JSON.parse(l));
}

export const spent = () => readLines("e1-cost.jsonl").reduce((s, c) => s + c.cost, 0);

function guard(estimate) {
  const total = spent();
  if (total + estimate > CAP_USD) throw new Error(`cap: US$${total.toFixed(2)} spent, this call could reach US$${(total + estimate).toFixed(2)} > US$${CAP_USD}`);
}

function readKey() {
  if (!existsSync(".env")) return null;
  const m = readFileSync(".env", "utf8").match(/^ANTHROPIC_API_KEY=(.+)$/m);
  return m ? m[1].trim() : null;
}

async function reviewClef(files, prompt, runKey) {
  const findings = [];
  const windows = [];
  const usage = { input_tokens: 0, output_tokens: 0 };
  for (const f of reviewedFiles(files)) {
    // v3 (prompt work on dev): 5-line windows, so a yes points closer to the defect.
    for (const window of addedWindows(f.patch, prompt === "v3" ? 5 : 11)) {
      const body = clefRequest(f.filename, f.patch, window, prompt);
      guard(costOf("clef", { input_tokens: body.state.source.length / 2 }));
      const res = await fetch(CLEF_URL, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body), signal: AbortSignal.timeout(120_000) });
      const raw = await res.json();
      if (!res.ok || raw.error) throw new Error(`Clef: ${raw.error ?? res.status}`);
      const cost = costOf("clef", raw.usage ?? {});
      appendLine("e1-cost.jsonl", { at: new Date().toISOString(), system: "clef", model: "clef", runKey, usage: raw.usage, cost });
      usage.input_tokens += raw.usage?.input_tokens ?? 0;
      // Every window's yes probabilities are kept, so the threshold can be chosen on dev.
      windows.push({ file: f.filename, ...window, p: Object.fromEntries(Object.entries(raw.answers ?? {}).map(([k, v]) => [k, v?.noul])) });
      findings.push(...clefFindings(raw, f.filename, window, CLEF_THRESHOLD[prompt] ?? 0.5));
    }
  }
  return { findings, windows, usage, cost: costOf("clef", usage) };
}

async function reviewClaude(client, pair, files, prompt, runKey) {
  const user = claudeUserMessage(pair.title, pair.body, files);
  guard(costOf(CLAUDE_MODEL, { input_tokens: (user.length + 2000) / 3, output_tokens: 8000 }));
  const msg = await client.messages.create({
    model: CLAUDE_MODEL,
    max_tokens: 16000,
    system: SYSTEM_PROMPTS[prompt],
    output_config: { effort: "medium", format: { type: "json_schema", schema: FINDINGS_SCHEMA } },
    messages: [{ role: "user", content: user }],
  });
  const cost = costOf(CLAUDE_MODEL, msg.usage);
  appendLine("e1-cost.jsonl", { at: new Date().toISOString(), system: "claude", model: CLAUDE_MODEL, runKey, usage: msg.usage, cost });
  if (msg.stop_reason === "refusal") return { findings: [], usage: msg.usage, cost, refusal: msg.stop_details ?? true };
  const text = msg.content.filter((b) => b.type === "text").map((b) => b.text).join("");
  return { findings: JSON.parse(text).findings, usage: msg.usage, cost, stop: msg.stop_reason };
}

runIfMain(import.meta.url, async () => {
  const { values } = parseArgs({ options: { system: { type: "string" }, source: { type: "string", default: "g2" }, set: { type: "string", default: "dev" }, limit: { type: "string" }, prompt: { type: "string", default: "v1" } } });
  const pairs = frozenPairs(`${values.source}-pairs.jsonl`).filter((p) => p.set === values.set);
  // A fixed seeded order, so --limit 10 is always the same pilot.
  const order = shuffle(pairs, seededRandom(SEED));
  const chosen = values.limit ? order.slice(0, Number(values.limit)) : order;
  let client = null;
  if (values.system === "claude") {
    const apiKey = readKey();
    if (!apiKey) throw new Error("no ANTHROPIC_API_KEY in defect-study/.env");
    const { default: Anthropic } = await import("@anthropic-ai/sdk");
    client = new Anthropic({ apiKey });
  }
  const done = new Set(readLines("e1-reviews.jsonl").map((r) => r.runKey));
  const random = seededRandom(SEED + 1);
  for (const pair of chosen) {
    const versions = random() < 0.5 ? ["defective", "clean"] : ["clean", "defective"];
    for (const [k, version] of versions.entries()) {
      const runKey = `${values.system}|${values.prompt}|${values.source}|${pair.id}|${version}`;
      if (done.has(runKey)) continue;
      const files = version === "defective" ? pair.defective : pair.clean;
      const out = values.system === "clef" ? await reviewClef(files, values.prompt, runKey) : await reviewClaude(client, pair, files, values.prompt, runKey);
      appendLine("e1-reviews.jsonl", { runKey, system: values.system, prompt: values.prompt, source: values.source, set: values.set, pairId: pair.id, version, order: k, ...out });
    }
  }
  console.log(`${values.system} ${values.prompt} ${values.source}/${values.set}: ${chosen.length} pairs; spent so far US$${spent().toFixed(4)}`);
});
