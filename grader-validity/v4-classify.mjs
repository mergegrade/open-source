// V4 step 2 (V4-PREREGISTRATION.md): label each top-level human review comment M (asks for a
// maintainability change) or O (anything else) with Claude Code (claude-sonnet-5-5, Amendment 1), 20 comments
// per run, no tools. Resumable: v4-labels.jsonl is appended and ids already there are skipped.
//   env -i PATH="$PATH" HOME="$HOME" USER="$USER" node v4-classify.mjs   → v4-labels.jsonl
import { spawnSync } from "node:child_process";
import { appendFileSync, existsSync, readFileSync } from "node:fs";

export const MODEL = "claude-sonnet-5-5"; // Amendment 1 (was claude-opus-5-5)
const BATCH = 20;
const MAX_BODY = 1500;

export const QUESTION = `Does the comment ask the author to change the code to make it easier to read, understand or change later, without saying the code is wrong?

- **M**: naming, splitting or restructuring functions/modules, removing duplication, simplifying logic, reducing nesting or complexity, removing dead or unused code, clearer types or fewer casts, explaining code with comments or docstrings, moving code to a better place, consistency with project conventions.
- **O**: anything else: a bug or wrong behaviour, a question, missing or wrong tests, performance, security, API or product behaviour, user-facing text, formatting/whitespace only, praise or thanks, "nit" about style that a formatter would fix, or a comment whose meaning is unclear.`;

export function prompt(items) {
  const body = items.map((c) => `### Comment ${c.id}\nFile: ${c.path}\n\n\`\`\`diff\n${c.hunk}\n\`\`\`\n\nComment:\n> ${String(c.body).slice(0, MAX_BODY).replace(/\n/g, "\n> ")}\n`).join("\n");
  return `You are labelling code review comments from open-source pull requests for a study.\n\n${QUESTION}\n\nReply with exactly one line per comment and nothing else: \`<id> M\` or \`<id> O\`.\n\n${body}`;
}

/** {id: "M"|"O"} from the reply; ids not asked for are ignored. */
export function parseReply(text, ids) {
  const want = new Set(ids.map(String));
  const out = {};
  for (const line of String(text).split("\n")) {
    const m = line.trim().replace(/[`*]/g, "").match(/^(\d+)\s*[:\-]?\s*(M|O)\b/i);
    if (m && want.has(m[1])) out[m[1]] = m[2].toUpperCase();
  }
  return out;
}

export const topLevel = (comments) => comments.filter((c) => c.reply === 0);

function run(text) {
  const r = spawnSync("claude", ["-p", text, "--model", MODEL, "--output-format", "json", "--setting-sources", "project", "--strict-mcp-config", "--no-session-persistence"], { encoding: "utf8", timeout: 10 * 60_000, maxBuffer: 1 << 28, cwd: "/tmp" });
  if (r.status !== 0) throw new Error(`claude exited ${r.status}: ${(r.stderr ?? "").slice(0, 300)}`);
  const out = JSON.parse(r.stdout);
  return { text: out.result ?? "", cost: out.total_cost_usd ?? 0 };
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const comments = topLevel(readFileSync("v4-comments.jsonl", "utf8").trim().split("\n").map((l) => JSON.parse(l)));
  const done = new Set(existsSync("v4-labels.jsonl") ? readFileSync("v4-labels.jsonl", "utf8").trim().split("\n").filter(Boolean).map((l) => String(JSON.parse(l).id)) : []);
  const todo = comments.filter((c) => !done.has(String(c.id)));
  console.log(`${todo.length} comments to label (${done.size} done)`);
  let cost = 0;
  for (let i = 0; i < todo.length; i += BATCH) {
    const batch = todo.slice(i, i + BATCH);
    let labels = {};
    for (let attempt = 1; attempt <= 2 && Object.keys(labels).length < batch.length; attempt++) {
      const r = run(prompt(batch.filter((c) => !labels[c.id])));
      cost += r.cost;
      labels = { ...labels, ...parseReply(r.text, batch.map((c) => c.id)) };
    }
    for (const c of batch) if (labels[c.id]) appendFileSync("v4-labels.jsonl", JSON.stringify({ id: c.id, label: labels[c.id], at: new Date().toISOString() }) + "\n");
    console.log(`${new Date().toISOString()} ${Math.min(i + BATCH, todo.length)}/${todo.length} list-price US$${cost.toFixed(2)}`);
  }
  console.log("done");
}
