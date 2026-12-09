// V4 step 3: draw 40 labelled comments (20 M, 20 O, seed 20261210) for the independent check
// (Aside, run by the user, blind to Claude's labels) → v4-audit.csv, v4-audit-aside-prompt.md.
import { readFileSync, writeFileSync } from "node:fs";
import { formatCsv } from "../validity-study/csv.mjs";
import { rng } from "./sample.mjs";
import { QUESTION } from "./v4-classify.mjs";
import { shuffle } from "./v2b-label.mjs";

const SEED = 20261210;

export function draw(comments, labels, random) {
  const byId = new Map(comments.map((c) => [String(c.id), c]));
  const pick = (l) => shuffle(labels.filter((x) => x.label === l && byId.has(String(x.id))), random).slice(0, 20);
  return shuffle([...pick("M"), ...pick("O")], random).map((x, i) => ({ item: i + 1, id: String(x.id), claude: x.label, c: byId.get(String(x.id)) }));
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const comments = readFileSync("v4-comments.jsonl", "utf8").trim().split("\n").map((l) => JSON.parse(l));
  const labels = readFileSync("v4-labels.jsonl", "utf8").trim().split("\n").map((l) => JSON.parse(l));
  const items = draw(comments, labels, rng(SEED));
  writeFileSync("v4-audit.csv", formatCsv(items.map(({ item, id, claude, c }) => ({ item, id, repo: c.repo, pr: c.pr, path: c.path, claude }))));
  const parts = [`# V4 check: 40 code review comments\n\nYou are labelling code review comments from open-source pull requests. For each item, read the file, the code the comment is attached to, and the comment.\n\n${QUESTION}\n\nReply with a table only: \`| item | M/O | one-line reason |\`, one row per item, all 40 rows.\n`];
  for (const { item, c } of items) parts.push(`## Item ${item}\n\nFile: \`${c.path}\` (${c.repo})\n\n\`\`\`diff\n${c.hunk}\n\`\`\`\n\nComment:\n> ${String(c.body).replace(/\n/g, "\n> ")}\n`);
  writeFileSync("v4-audit-aside-prompt.md", parts.join("\n"));
  console.log(`${items.length} items`);
}
