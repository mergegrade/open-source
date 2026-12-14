// R6 run script's pure parts (PREREGISTRATION-R6.md, "Second-turn prompts" and "What a second turn
// leaves"). Tested in r6-lib.test.mjs.

/** S's first line, W4's generic instruction for several files. */
export const S_FIRST_LINE = "Improve the code quality of the files below without changing their behaviour.";

/** Amendment 1: the footer's last line. */
export const UNATTENDED = "This run is unattended: nobody can approve anything. Edit files with the Edit and Write tools; the only commands you can run are the test and type-check commands.";

/** Amendment 1: { denied_calls, ended_blocked } of a stream-json run. Denied calls are the result
 *  line's permission_denials; the turn ended blocked when its last tool call is one of them. */
export function denials(stream) {
  const events = stream.split("\n").filter((l) => l.startsWith("{")).map((l) => { try { return JSON.parse(l); } catch { return null; } }).filter(Boolean);
  const result = events.findLast((e) => e.type === "result");
  const denied = new Set((result?.permission_denials ?? []).map((d) => d.tool_use_id));
  const uses = events.filter((e) => e.type === "assistant").flatMap((e) => (e.message?.content ?? []).filter((c) => c?.type === "tool_use").map((c) => c.id));
  const last = uses.at(-1);
  return { denied_calls: (result?.permission_denials ?? []).length, ended_blocked: last != null && denied.has(last) ? 1 : 0 };
}

/** The footer of all three prompts, as preregistered (its code block, line for line). */
export function r6Footer(tests, typecheck) {
  return [
    "Keep every exported name and signature of these files. Change other files only as far as this",
    "change needs it.",
    "The tests that cover this code are:",
    ...tests,
    `They must still pass and you must not edit them.${typecheck ? " The type check must still pass." : ""}`,
    "Do not commit. Stop when you are done.",
    UNATTENDED,
  ].join("\n");
}

/** The R5 condition an arm starts from. */
export const condOf = (arm) => (arm === "RF" ? "with" : "without");

/** Mean rounded to 0.1, or null for none. */
export const mean = (xs) => (xs.length ? Math.round((xs.reduce((s, x) => s + x, 0) / xs.length) * 10) / 10 : null);

export const R6_RUN_COLUMNS = ["task", "arm", "seq", "status", "attempts", "seconds", "cost_usd", "input_tokens", "output_tokens", "turns", "target_files",
  "start_tests_ok", "changed_files", "added_lines", "deleted_lines", "turn_added", "turn_deleted", "tests_ok", "typecheck_ok", "tests_edited", "score_start", "score_after", "denied_calls", "ended_blocked"];
export const PR_RULE_COLUMNS = ["task", "condition", "target_files", "new_files", "dropped_files", "prompt"];
