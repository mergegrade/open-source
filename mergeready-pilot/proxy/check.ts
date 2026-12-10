// Pure part of the scoring proxy: the request it accepts and the text it answers with. The gate
// and the fix prompt are the product's own functions (src/feedback/gate.ts, prompt.ts of
// mergegrade-app), passed in so this file can be tested without the app checkout.

export interface CheckFile {
  path: string;
  source: string;
  /** The file at the task's start commit; null for a new file. */
  base: string | null;
}

export interface CheckRequest {
  files: CheckFile[];
  /** Free text from the client (round number), only logged. */
  label: string;
}

export type FileScore =
  | { status: "scored"; score: number; criteria: Record<string, number>; lines: number }
  | { status: "unscored"; reason: string };

export interface ScoredPair {
  path: string;
  head: FileScore;
  base: FileScore | null;
}

/** The FileOutcome shape of mergegrade-app src/feedback/score.ts, as far as the gate and the
 *  prompt read it. */
export interface Outcome {
  path: string;
  status: "scored" | "unscored";
  score?: number;
  base?: number | null;
  lines: number;
  criteria?: Record<string, number>;
  reason?: string;
}

export interface GateMissLike {
  path: string;
  score: number;
  required: number;
  why: string;
}

export interface ProductCode {
  evaluateGate(files: Outcome[], gate: { mode: "required"; newLogicFile: number; newDeclarationFile: number }): { passed: boolean; checked: number; misses: GateMissLike[] };
  fixPrompt(files: Outcome[], pick: "attention", misses: GateMissLike[]): string | null;
  isScoredPath(path: string): boolean;
}

/** The product's default bars (`.quality.yml`): 85 for a file with logic, 90 for types only.
 *  Without the analyzer's function count every file is held to the logic bar. */
export const GATE = { mode: "required", newLogicFile: 85, newDeclarationFile: 90 } as const;

const isFile = (f: unknown): f is CheckFile => {
  if (typeof f !== "object" || f === null) return false;
  const { path, source, base } = f as Record<string, unknown>;
  return typeof path === "string" && typeof source === "string" && (base === null || typeof base === "string");
};

export function parseCheckRequest(text: string): CheckRequest | null {
  let input: unknown;
  try {
    input = JSON.parse(text);
  } catch {
    return null;
  }
  if (typeof input !== "object" || input === null) return null;
  const { files, label } = input as Record<string, unknown>;
  if (!Array.isArray(files) || !files.every(isFile)) return null;
  return { files, label: typeof label === "string" ? label.slice(0, 80) : "" };
}

export function toOutcome(pair: ScoredPair): Outcome {
  const base = pair.base === null ? null : pair.base.status === "scored" ? pair.base.score : undefined;
  if (pair.head.status !== "scored") return { path: pair.path, status: "unscored", lines: 0, reason: pair.head.reason };
  return { path: pair.path, status: "scored", score: pair.head.score, base, lines: pair.head.lines, criteria: pair.head.criteria };
}

const fmt = (x: number) => x.toFixed(1);

function fileLine(o: Outcome): string {
  if (o.status !== "scored" || o.score === undefined) return `- ${o.path}: not scored (${o.reason ?? "unscored"})`;
  const start = typeof o.base === "number" ? `start ${fmt(o.base)}` : "new file";
  return `- ${o.path}: ${fmt(o.score)} (${start})`;
}

export function renderReply(product: ProductCode, pairs: ScoredPair[], skipped: number): { passed: boolean; text: string } {
  const outcomes = pairs.map(toOutcome);
  const gate = product.evaluateGate(outcomes, GATE);
  const lines = [`MergeGrade check: ${gate.passed ? "PASSED" : "FAILED"} (${gate.checked} scored file${gate.checked === 1 ? "" : "s"}${skipped ? `, ${skipped} not graded: tests, docs or other types` : ""})`];
  lines.push(...outcomes.map(fileLine));
  if (!gate.passed) {
    lines.push("", ...gate.misses.map((m) => `Below the bar: ${m.path} ${fmt(m.score)} < ${fmt(m.required)} (${m.why})`));
    const prompt = product.fixPrompt(outcomes, "attention", gate.misses);
    if (prompt) lines.push("", "Fix prompt:", prompt);
  }
  return { passed: gate.passed, text: lines.join("\n") + "\n" };
}
