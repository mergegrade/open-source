// V1 scoring: every original 5 times and every applicable variant once, through the production
// engine (POST /internal/score-file, noCache), one request at a time, in a seeded random order
// so time-of-day drift does not line up with a variant kind. Resumable: results are appended to
// scores.jsonl and requests already there are skipped.
//   INTERNAL_TOKEN=$(cat ~/.mergegrade-internal-token) node score.mjs [https://app.mergegrade.dev]
import { createHash } from "node:crypto";
import { appendFileSync, existsSync, readFileSync } from "node:fs";
import { parseCsv } from "../validity-study/csv.mjs";
import { rng, SEED } from "./sample.mjs";

export const RETESTS = 5;
const OUT = "scores.jsonl";

/** The requests to make: [id, kind, rep], originals 5 times, applicable variants once. */
export function plan(sample, manifest, random) {
  const jobs = sample.flatMap((r) => Array.from({ length: RETESTS }, (_, rep) => ({ id: r.id, kind: "O", rep })));
  for (const m of manifest) if (m.applicable === "1") jobs.push({ id: m.id, kind: m.kind, rep: 0 });
  for (let i = jobs.length - 1; i > 0; i--) {
    const j = Math.floor(random() * (i + 1));
    [jobs[i], jobs[j]] = [jobs[j], jobs[i]];
  }
  return jobs;
}

export const jobKey = (j) => `${j.id}/${j.kind}/${j.rep}`;

/** Variant files whose sha256 differs from manifest.csv (built elsewhere with other tools). */
export function mismatches(manifest, read) {
  return manifest.filter((m) => createHash("sha256").update(read(m)).digest("hex") !== m.sha256).map((m) => `${m.id}/${m.kind}`);
}

async function scoreOne(base, token, path, source, fetcher = fetch) {
  const res = await fetcher(`${base}/internal/score-file`, {
    method: "POST",
    headers: { authorization: `Bearer ${token}`, "content-type": "application/json" },
    body: JSON.stringify({ path, source, noCache: true }),
  });
  if (!res.ok) throw new Error(`${res.status} scoring ${path}`);
  const { result, ms } = await res.json();
  return { status: result.status, score: result.score ?? null, criteria: result.criteria ?? null, lines: result.lines, ms };
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const base = process.argv[2] ?? "https://app.mergegrade.dev";
  const token = process.env.INTERNAL_TOKEN;
  if (!token) throw new Error("set INTERNAL_TOKEN");
  const sample = parseCsv(readFileSync("sample.csv", "utf8"));
  const manifest = parseCsv(readFileSync("manifest.csv", "utf8"));
  const byId = new Map(sample.map((r) => [r.id, r]));
  const ext = (id) => byId.get(id).path.match(/\.[^./]+$/)[0];
  const bad = mismatches(manifest, (m) => readFileSync(`work/variants/${m.id}/${m.kind}${ext(m.id)}`, "utf8"));
  if (bad.length && !process.env.ACCEPT_LOCAL) throw new Error(`variants differ from manifest.csv: ${bad.slice(0, 10).join(" ")} (${bad.length})`);
  const done = new Set(existsSync(OUT) ? readFileSync(OUT, "utf8").trim().split("\n").filter(Boolean).map((l) => jobKey(JSON.parse(l))) : []);
  const jobs = plan(sample, manifest, rng(SEED)).filter((j) => !done.has(jobKey(j)));
  console.log(`${jobs.length} requests to go (${done.size} done)`);
  for (const [i, job] of jobs.entries()) {
    const row = byId.get(job.id);
    const file = job.kind === "O" ? `work/src/${job.id}${ext(job.id)}` : `work/variants/${job.id}/${job.kind}${ext(job.id)}`;
    let out;
    for (let attempt = 1; ; attempt++) {
      try {
        out = await scoreOne(base, token, row.path, readFileSync(file, "utf8"));
        break;
      } catch (err) {
        if (attempt >= 3) throw err;
        await new Promise((r) => setTimeout(r, 5000 * attempt));
      }
    }
    appendFileSync(OUT, JSON.stringify({ ...job, ...out, at: new Date().toISOString() }) + "\n");
    if (i % 25 === 0) console.log(`${new Date().toISOString()} ${i + 1}/${jobs.length} ${jobKey(job)} ${out.score} ${out.ms}ms`);
  }
  console.log("done");
}
