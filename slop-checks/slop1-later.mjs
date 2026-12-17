// Later steps of slop1-run.mjs: planted copies and the list of items to label (SLOP1-PREREGISTRATION.md).
// Excerpts of public code for the labellers go to slop1-excerpts.jsonl, which is not committed.
import { existsSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";

/** The first top-level function of 8 to 40 lines: JS/TS `function` declarations, Python `def`.
 *  Amendment 2 passes { minLines: 10, minTokens: 100, count } so the function is in scope for both sets. */
export function firstFunction(text, fam, { minLines = 8, maxLines = 40, minTokens = 0, count = null } = {}) {
  const lines = text.split("\n");
  for (let i = 0; i < lines.length; i++) {
    const m = fam === "py" ? /^(?:async\s+)?def\s+(\w+)\s*\(([^)]*)\)/.exec(lines[i]) : /^(?:export\s+)?(?:default\s+)?(?:async\s+)?function\s*\*?\s*(\w+)\s*\(([^)]*)\)/.exec(lines[i]);
    if (!m) continue;
    let end = -1;
    for (let j = i + 1; j < lines.length; j++) {
      if (fam === "py" ? lines[j].trim() && !/^\s/.test(lines[j]) : /^}/.test(lines[j])) { end = fam === "py" ? j - 1 : j; break; }
    }
    if (fam === "py" && end === -1) end = lines.length - 1;
    while (fam === "py" && end > i && !lines[end].trim()) end--;
    const size = end - i + 1;
    const body = lines.slice(i, end + 1).join("\n");
    if (end > i && size >= minLines && size <= maxLines && (!minTokens || count(body, fam) >= minTokens)) return { name: m[1], params: m[2], text: body, size };
  }
  return null;
}

/** The same function with its name and parameter names changed. */
export function renamed(fn) {
  const params = fn.params.split(",").map((p) => /^\s*\*{0,2}([A-Za-z_$][\w$]*)/.exec(p)?.[1]).filter((p) => p && p !== "self" && p !== "cls");
  let text = fn.text.replace(new RegExp(`\\b${fn.name}\\b`, "g"), `${fn.name}Copy`);
  params.forEach((p, i) => (text = text.replace(new RegExp(`(?<![\\w$.])${p.replace("$", "\\$")}(?![\\w$])`, "g"), `arg${i}`)));
  return text;
}

const PER_PR = 5;
const SEED_KEYS = ["repo", "pr", "variant", "target", "origin", "planted_start", "planted_end", "status", "found_t100", "found_t50", "error"];
const REVIEW_KEYS = ["n", "repo", "pr", "kind", "head", "clone_kind", "path", "start", "end", "other_path", "other_start", "other_end", "sets", "link", "other_link"];

async function seeded(ctx) {
  const prs = ctx.readCsv("slop1-prs.csv").filter((r) => r.kind === "human" && r.status === "ok");
  const done = ctx.readCsv("slop1-seeded.csv").length;
  if (done) throw new Error("slop1-seeded.csv exists");
  let made = 0;
  for (const p of ctx.shuffled(prs, ctx.SEED + 1)) {
    if (made >= ctx.SEEDED) break;
    let dir;
    try {
      dir = await ctx.openRepo(p.repo);
      const { head, base } = await ctx.prCommits(dir, p.pr);
      const changed = (await ctx.git(dir, ["diff", "--name-only", "-M", base, head])).split("\n").filter((f) => f && ctx.isSource(f) && ctx.family(f));
      const tree = (await ctx.git(dir, ["ls-tree", "-r", "-z", "--name-only", head])).split("\0").filter((f) => f && ctx.isSource(f) && ctx.family(f));
      const inScope = (f) => ctx.RUN !== 2 || !ctx.isStandalone(f);
      const target = changed.filter((f) => tree.includes(f) && inScope(f)).sort()[0];
      if (!target) continue;
      const fam = ctx.family(target);
      let origin = null, fn = null;
      const sizing = ctx.RUN === 2 ? { minLines: 10, minTokens: 100, count: ctx.countTokens } : {};
      for (const f of ctx.shuffled(tree.filter((x) => ctx.family(x) === fam && !changed.includes(x) && inScope(x)).sort(), ctx.SEED + 1)) {
        fn = firstFunction(await ctx.git(dir, ["show", `${head}:${f}`]), fam, sizing);
        if (fn) { origin = f; break; }
      }
      if (!fn) continue;
      const targetText = await ctx.git(dir, ["show", `${head}:${target}`]);
      const baseLen = targetText.endsWith("\n") ? targetText.split("\n").length - 1 : targetText.split("\n").length;
      for (const variant of ["exact", "renamed"]) {
        const body = variant === "exact" ? fn.text : renamed(fn);
        const start = baseLen + 2, end = baseLen + 1 + body.split("\n").length;
        const planted = new Set(Array.from({ length: end - start + 1 }, (_, i) => start + i));
        const r = await ctx.detectPr(dir, head, base, {
          added: new Map([[target, planted]]),
          write: (wt) => writeFileSync(join(wt, target), `${targetText.replace(/\n?$/, "\n")}\n${body}\n`),
        });
        const hit = (res) => res.clones.some((c) => c.path === target && c.lines[1] >= start && c.lines[0] <= end && c.other.path === origin) ? 1 : 0;
        ctx.appendCsv(ctx.out("slop1-seeded.csv"), { repo: p.repo, pr: p.pr, variant, target, origin, planted_start: start, planted_end: end, status: "ok", found_t100: hit(r.result.t100), found_t50: hit(r.result.t50) }, SEED_KEYS);
      }
      made++;
      console.log(made, p.repo, p.pr, target, "<-", origin);
    } catch (err) {
      ctx.appendCsv(ctx.out("slop1-seeded.csv"), { repo: p.repo, pr: p.pr, status: "error", error: String(err.message ?? err).split("\n")[0].slice(0, 200) }, SEED_KEYS);
    } finally {
      if (dir) rmSync(dir, { recursive: true, force: true });
    }
  }
}

async function reviewList(ctx) {
  const ok = new Set(ctx.readCsv("slop1-prs.csv").filter((r) => r.status === "ok").map((r) => `${r.repo}#${r.pr}`));
  const items = new Map();
  for (const c of ctx.readCsv("slop1-clones.csv")) {
    if (!ok.has(`${c.repo}#${c.pr}`)) continue;
    const key = `${c.repo}#${c.pr}:${c.path}:${c.start}-${c.end}:${c.other_path}:${c.other_start}-${c.other_end}`;
    const item = items.get(key) ?? { ...c, sets: [] };
    item.sets.push(c.set);
    items.set(key, item);
  }
  const keys = [...items.keys()].sort();
  // Amendment 2: at most PER_PR items from one PR, taken in seeded order.
  const perPr = new Map();
  const picked = ctx.shuffled(keys, ctx.SEED + 2).filter((k) => {
    if (ctx.RUN !== 2) return true;
    const pr = k.split(":")[0];
    perPr.set(pr, (perPr.get(pr) ?? 0) + 1);
    return perPr.get(pr) <= PER_PR;
  }).slice(0, ctx.REVIEW_MAX);
  if (existsSync(ctx.out("slop1-review.csv"))) throw new Error("slop1-review.csv exists");
  const excerpts = [];
  const byRepo = new Map();
  picked.forEach((k, i) => {
    const it = { ...items.get(k), n: i + 1 };
    byRepo.set(it.repo, [...(byRepo.get(it.repo) ?? []), it]);
  });
  const rows = [];
  for (const [repo, list] of byRepo) {
    const dir = await ctx.openRepo(repo);
    try {
      for (const it of list) {
        await ctx.prCommits(dir, it.pr);
        const show = async (p) => (await ctx.git(dir, ["show", `${it.head}:${p}`])).split("\n");
        const cut = (lines, s, e) => lines.slice(Math.max(0, s - 4), e + 3).map((l, i) => `${Math.max(1, s - 3) + i}: ${l}`).join("\n");
        const mine = await show(it.path);
        const other = it.other_path === it.path ? mine : await show(it.other_path);
        excerpts.push({ n: it.n, repo, pr: it.pr, clone_kind: it.clone_kind, path: it.path, lines: [Number(it.start), Number(it.end)], other_path: it.other_path, other_lines: [Number(it.other_start), Number(it.other_end)], added: cut(mine, Number(it.start), Number(it.end)), other: cut(other, Number(it.other_start), Number(it.other_end)) });
        rows.push({ ...it, sets: it.sets.join("+"), link: `https://github.com/${repo}/blob/${it.head}/${it.path}#L${it.start}-L${it.end}`, other_link: `https://github.com/${repo}/blob/${it.head}/${it.other_path}#L${it.other_start}-L${it.other_end}` });
      }
    } finally {
      rmSync(dir, { recursive: true, force: true });
    }
  }
  rows.sort((a, b) => a.n - b.n).forEach((r) => ctx.appendCsv(ctx.out("slop1-review.csv"), r, REVIEW_KEYS));
  writeFileSync(ctx.out("slop1-excerpts.jsonl"), excerpts.sort((a, b) => a.n - b.n).map((e) => JSON.stringify(e)).join("\n") + "\n");
  console.log(rows.length, "items of", items.size);
}

export async function main(cmd, ctx) {
  if (cmd === "seeded") return seeded(ctx);
  if (cmd === "review-list") return reviewList(ctx);
  if (cmd === "analyze") return (await import("./slop1-analyze.mjs")).analyze(ctx);
  throw new Error(`unknown step ${cmd}`);
}

export const _test = { readFileSync };
