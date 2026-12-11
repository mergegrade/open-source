// Host-side scoring proxy for the MergeReady pilot, arm B (PREREGISTRATION.md). The agent in the
// task container posts the files it changed; this process scores them with the production engine
// through /internal/score-file and answers with the gate result and the product's own fix prompt.
// The internal token stays on the host: it is read from a file here and never sent back.
//
// Run from a mergegrade-app checkout (it imports the product's gate and prompt code):
//   cd ~/Programming/mergegrade-app-deploy && \
//     MG_APP_DIR=$PWD npx tsx <open-source>/mergeready-pilot/proxy/score-proxy.ts
// Env: MG_TOKEN_FILE (default ~/.mergegrade-internal-token), MG_BASE_URL (default
// https://app.mergegrade.dev), MG_PROXY_HOST (default 127.0.0.1), MG_PROXY_PORT (default 8787),
// MG_PROXY_LOG (default ./proxy-log.jsonl), MG_GATE_MODE (ratchet | step5 | absolute, default
// ratchet; PREREGISTRATION-GATE.md). One proxy serves one mode: restart it between arms.
import { appendFileSync, readFileSync } from "node:fs";
import { createServer, type IncomingMessage, type ServerResponse } from "node:http";
import { homedir } from "node:os";
import { join, resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { parseCheckRequest, parseGateMode, renderReply, type FileScore, type GateMode, type ProductCode } from "./check";

const APP_DIR = resolve(process.env.MG_APP_DIR ?? process.cwd());
const BASE_URL = process.env.MG_BASE_URL ?? "https://app.mergegrade.dev";
const HOST = process.env.MG_PROXY_HOST ?? "127.0.0.1";
const PORT = Number(process.env.MG_PROXY_PORT ?? 8787);
const LOG = process.env.MG_PROXY_LOG ?? "proxy-log.jsonl";
const MODE: GateMode = parseGateMode(process.env.MG_GATE_MODE);
/** Larger bodies are refused before reading on (the engine's own limit is 400,000 characters a file). */
const MAX_BODY = 4_000_000;

async function loadProduct(): Promise<ProductCode> {
  const mod = (p: string) => import(pathToFileURL(join(APP_DIR, p)).href);
  const [gate, prompt, language] = await Promise.all([mod("src/feedback/gate.ts"), mod("src/feedback/prompt.ts"), mod("src/scoring/language.ts")]);
  return { evaluateGate: gate.evaluateGate, fixPrompt: prompt.fixPrompt, isScoredPath: language.isScoredPath };
}

/** Base versions are scored once per content and kept for the life of the process, so every
 *  attempt at a task is held to the same bar (the judge's run-to-run spread is about 0.4). */
const baseScores = new Map<string, Promise<FileScore>>();

let token = "";

async function scoreSource(path: string, source: string): Promise<FileScore> {
  const res = await fetch(`${BASE_URL}/internal/score-file`, {
    method: "POST",
    headers: { authorization: `Bearer ${token}`, "content-type": "application/json" },
    body: JSON.stringify({ path, source, noCache: true }),
  });
  if (res.status === 413) return { status: "unscored", reason: "too_large" };
  if (!res.ok) throw new Error(`score-file ${res.status}`);
  const body: unknown = await res.json();
  return toFileScore(body);
}

/** The engine's answer, checked at the boundary: `{result: {status, score, criteria, lines}}`. */
export function toFileScore(body: unknown): FileScore {
  const result = typeof body === "object" && body !== null ? (body as { result?: unknown }).result : undefined;
  if (typeof result !== "object" || result === null) throw new Error("score-file: no result");
  const r = result as Record<string, unknown>;
  if (r.status !== "scored") return { status: "unscored", reason: typeof r.reason === "string" ? r.reason : "unscored" };
  if (typeof r.score !== "number" || typeof r.criteria !== "object" || r.criteria === null) throw new Error("score-file: malformed");
  return { status: "scored", score: r.score, criteria: r.criteria as Record<string, number>, lines: typeof r.lines === "number" ? r.lines : 0 };
}

function scoreBase(path: string, source: string): Promise<FileScore> {
  const key = `${path}\0${source}`;
  let hit = baseScores.get(key);
  if (!hit) {
    hit = scoreSource(path, source);
    hit.catch(() => baseScores.delete(key));
    baseScores.set(key, hit);
  }
  return hit;
}

function readBody(req: IncomingMessage): Promise<string> {
  return new Promise((ok, fail) => {
    let size = 0;
    const chunks: Buffer[] = [];
    req.on("data", (c: Buffer) => {
      size += c.length;
      if (size > MAX_BODY) {
        fail(new Error("too_large"));
        req.destroy();
      } else chunks.push(c);
    });
    req.on("end", () => ok(Buffer.concat(chunks).toString("utf8")));
    req.on("error", fail);
  });
}

async function handle(product: ProductCode, req: IncomingMessage, res: ServerResponse): Promise<void> {
  if (req.method !== "POST" || req.url !== "/check") {
    res.writeHead(404).end("POST /check\n");
    return;
  }
  const started = Date.now();
  const request = parseCheckRequest(await readBody(req));
  if (!request) {
    res.writeHead(400).end('body: {"files":[{"path":string,"source":string,"base":string|null}]}\n');
    return;
  }
  const files = request.files.filter((f) => product.isScoredPath(f.path));
  const scored = await Promise.all(
    files.map(async (f) => ({ path: f.path, head: await scoreSource(f.path, f.source), base: f.base === null ? null : await scoreBase(f.path, f.base) })),
  );
  const reply = renderReply(product, scored, request.files.length - files.length, MODE);
  appendFileSync(LOG, JSON.stringify({ at: new Date().toISOString(), ms: Date.now() - started, label: request.label, mode: MODE, files: scored, passed: reply.passed }) + "\n");
  res.writeHead(200, { "content-type": "text/plain; charset=utf-8" }).end(reply.text);
}

async function main(): Promise<void> {
  token = readFileSync(process.env.MG_TOKEN_FILE ?? join(homedir(), ".mergegrade-internal-token"), "utf8").trim();
  const product = await loadProduct();
  createServer((req, res) => {
    handle(product, req, res).catch((err: unknown) => {
      appendFileSync(LOG, JSON.stringify({ at: new Date().toISOString(), error: String(err) }) + "\n");
      if (!res.headersSent) res.writeHead(502);
      res.end("scoring failed; try once more, then finish without it\n");
    });
  }).listen(PORT, HOST, () => console.log(`score proxy on http://${HOST}:${PORT}/check (gate ${MODE}, log ${LOG})`));
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) void main();
