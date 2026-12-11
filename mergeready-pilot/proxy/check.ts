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

/** How a changed file's bar is set (gate experiment, PREREGISTRATION-GATE.md). The product's own
 *  gate holds a changed file to min(start, 85) and a new file to 85. `ratchet` keeps that
 *  (the pilot's arm B); `step5` raises a changed file's bar to min(start + 5, 85); `absolute`
 *  holds every changed file to 85. New files keep the product's bar in every mode. The modes work
 *  by moving the start score the product's gate compares against, so the gate, its 0.5-point
 *  tolerance and the fix prompt stay the product's own. */
export type GateMode = "ratchet" | "step5" | "absolute";

export function parseGateMode(value: string | undefined): GateMode {
  if (value === undefined || value === "" || value === "ratchet") return "ratchet";
  if (value === "step5" || value === "absolute") return value;
  throw new Error(`MG_GATE_MODE must be ratchet, step5 or absolute, not ${value}`);
}

export function barBase(start: number, mode: GateMode): number {
  if (mode === "absolute") return GATE.newLogicFile;
  if (mode === "step5") return Math.min(start + 5, GATE.newLogicFile);
  return start;
}

export function toOutcome(pair: ScoredPair, mode: GateMode = "ratchet"): Outcome {
  const start = pair.base === null ? null : pair.base.status === "scored" ? pair.base.score : undefined;
  const base = typeof start === "number" ? barBase(start, mode) : start;
  if (pair.head.status !== "scored") return { path: pair.path, status: "unscored", lines: 0, reason: pair.head.reason };
  return { path: pair.path, status: "scored", score: pair.head.score, base, lines: pair.head.lines, criteria: pair.head.criteria };
}

const fmt = (x: number) => x.toFixed(1);

function fileLine(o: Outcome, pair: ScoredPair): string {
  if (o.status !== "scored" || o.score === undefined) return `- ${o.path}: not scored (${o.reason ?? "unscored"})`;
  const start = pair.base?.status === "scored" ? `start ${fmt(pair.base.score)}` : "new file";
  return `- ${o.path}: ${fmt(o.score)} (${start})`;
}

export function renderReply(product: ProductCode, pairs: ScoredPair[], skipped: number, mode: GateMode = "ratchet"): { passed: boolean; text: string } {
  const outcomes = pairs.map((p) => toOutcome(p, mode));
  const gate = product.evaluateGate(outcomes, GATE);
  const lines = [`MergeGrade check: ${gate.passed ? "PASSED" : "FAILED"} (${gate.checked} scored file${gate.checked === 1 ? "" : "s"}${skipped ? `, ${skipped} not graded: tests, docs or other types` : ""})`];
  lines.push(...outcomes.map((o, i) => fileLine(o, pairs[i])));
  if (!gate.passed) {
    lines.push("", ...gate.misses.map((m) => `Below the bar: ${m.path} ${fmt(m.score)} < ${fmt(m.required)} (${m.why})`));
    const prompt = product.fixPrompt(outcomes, "attention", gate.misses);
    if (prompt) lines.push("", "Fix prompt:", prompt);
  }
  return { passed: gate.passed, text: lines.join("\n") + "\n" };
}
