// V4 Amendment 2: second independent check on the final labels. 20 M + 20 O (seed 20261213),
// excluding the 40 comments of the first check; the Aside prompt keeps the original definition
// (QUESTION), not the stricter labeller instruction.  → v4-audit2.csv, v4-audit2-aside-prompt.md
import { readFileSync, writeFileSync } from "node:fs";
import { formatCsv, parseCsv } from "../validity-study/csv.mjs";
import { rng } from "./sample.mjs";
import { QUESTION } from "./v4-classify.mjs";
import { draw } from "./v4-audit.mjs";

const SEED = 20261213;

if (import.meta.url === `file://${process.argv[1]}`) {
  const comments = readFileSync("v4-comments.jsonl", "utf8").trim().split("\n").map((l) => JSON.parse(l));
  const seen = new Set(parseCsv(readFileSync("v4-audit.csv", "utf8").replace(/\r\n/g, "\n")).map((r) => String(r.id)));
  const labels = readFileSync("v4-labels-final.jsonl", "utf8").trim().split("\n").map((l) => JSON.parse(l)).filter((l) => !seen.has(String(l.id)));
  const items = draw(comments, labels, rng(SEED));
  writeFileSync("v4-audit2.csv", formatCsv(items.map(({ item, id, claude, c }) => ({ item, id, repo: c.repo, pr: c.pr, path: c.path, claude }))));
  const parts = [`# V4 check 2: 40 code review comments\n\nYou are labelling code review comments from open-source pull requests. For each item, read the file, the code the comment is attached to, and the comment.\n\n${QUESTION}\n\nReply with a table only: \`| item | M/O | one-line reason |\`, one row per item, all 40 rows.\n`];
  for (const { item, c } of items) parts.push(`## Item ${item}\n\nFile: \`${c.path}\` (${c.repo})\n\n\`\`\`diff\n${c.hunk}\n\`\`\`\n\nComment:\n> ${String(c.body).replace(/\n/g, "\n> ")}\n`);
  writeFileSync("v4-audit2-aside-prompt.md", parts.join("\n"));
  console.log(`${items.length} items`);
}
