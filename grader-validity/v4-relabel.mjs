// V4 Amendment 2: relabel only the comments Sonnet labelled M with claude-opus-5-5 and a stricter
// instruction (same definition, explicit O cases). O labels stay. Writes v4-labels-strict.jsonl
// (Opus answers) and v4-labels-final.jsonl (final M/O for every labelled comment). Resumable.
//   env -i PATH="$PATH" HOME="$HOME" USER="$USER" node v4-relabel.mjs
import { spawnSync } from "node:child_process";
import { appendFileSync, existsSync, readFileSync, writeFileSync } from "node:fs";
import { parseReply, QUESTION } from "./v4-classify.mjs";

export const MODEL = "claude-opus-5-5";
const BATCH = 20;
const MAX_BODY = 1500;

export const STRICT = `${QUESTION}

Be strict. Label M only when the main request is a change to how the code is written so that a later reader or maintainer has an easier time, with behaviour left the same. Label O when the comment:
- proposes a different design, architecture, API, configuration or library choice, or asks to follow another component's approach for reasons other than readability;
- is about speed, memory, resource use or CI;
- asks a question, even a leading one, without clearly requesting a readability change;
- is about tests (missing, extra, weak or to be removed), documentation for users, README, changelog or error messages shown to users;
- points out a bug, a risk, a missing case, compatibility, or behaviour that should change;
- is praise, agreement, or explanation of why the code is the way it is.
When in doubt, label O.`;

export function prompt(items) {
  const body = items.map((c) => `### Comment ${c.id}\nFile: ${c.path}\n\n\`\`\`diff\n${c.hunk}\n\`\`\`\n\nComment:\n> ${String(c.body).slice(0, MAX_BODY).replace(/\n/g, "\n> ")}\n`).join("\n");
  return `You are labelling code review comments from open-source pull requests for a study.\n\n${STRICT}\n\nReply with exactly one line per comment and nothing else: \`<id> M\` or \`<id> O\`.\n\n${body}`;
}

/** Final labels: Sonnet O stays O; Sonnet M becomes the Opus answer (dropped if none). One row per id. */
export function finalLabels(labels, strict) {
  const s = new Map(strict.map((x) => [String(x.id), x.label]));
  const out = new Map();
  for (const l of labels) out.set(String(l.id), l.label === "M" ? s.get(String(l.id)) : "O");
  return [...out].filter(([, v]) => v).map(([id, label]) => ({ id, label }));
}

const jsonl = (p) => (existsSync(p) ? readFileSync(p, "utf8").trim().split("\n").filter(Boolean).map((l) => JSON.parse(l)) : []);

function run(text) {
  const r = spawnSync("claude", ["-p", text, "--model", MODEL, "--output-format", "json", "--setting-sources", "project", "--strict-mcp-config", "--no-session-persistence"], { encoding: "utf8", timeout: 10 * 60_000, maxBuffer: 1 << 28, cwd: "/tmp" });
  if (r.status !== 0) throw new Error(`claude exited ${r.status}: ${(r.stderr ?? "").slice(0, 300)}`);
  const out = JSON.parse(r.stdout);
  return { text: out.result ?? "", cost: out.total_cost_usd ?? 0 };
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const comments = new Map(jsonl("v4-comments.jsonl").map((c) => [String(c.id), c]));
  const labels = jsonl("v4-labels.jsonl");
  const done = new Set(jsonl("v4-labels-strict.jsonl").map((x) => String(x.id)));
  const ids = [...new Set(labels.filter((l) => l.label === "M").map((l) => String(l.id)))];
  const todo = ids.filter((id) => !done.has(id)).map((id) => comments.get(id));
  console.log(`${todo.length} M comments to relabel (${done.size} done)`);
  let cost = 0;
  for (let i = 0; i < todo.length; i += BATCH) {
    const batch = todo.slice(i, i + BATCH);
    let got = {};
    for (let attempt = 1; attempt <= 2 && Object.keys(got).length < batch.length; attempt++) {
      const r = run(prompt(batch.filter((c) => !got[c.id])));
      cost += r.cost;
      got = { ...got, ...parseReply(r.text, batch.map((c) => c.id)) };
    }
    for (const c of batch) if (got[c.id]) appendFileSync("v4-labels-strict.jsonl", JSON.stringify({ id: c.id, label: got[c.id], at: new Date().toISOString() }) + "\n");
    console.log(`${new Date().toISOString()} ${Math.min(i + BATCH, todo.length)}/${todo.length} list-price US$${cost.toFixed(2)}`);
  }
  const final = finalLabels(labels, jsonl("v4-labels-strict.jsonl"));
  writeFileSync("v4-labels-final.jsonl", final.map((x) => JSON.stringify(x)).join("\n") + "\n");
  console.log(`final: ${final.filter((x) => x.label === "M").length} M, ${final.filter((x) => x.label === "O").length} O`);
}
