// R6 run script's pure parts (PREREGISTRATION-R6.md, "Second-turn prompts" and "What a second turn
// leaves"). Tested in r6-lib.test.mjs.

/** S's first line, W4's generic instruction for several files. */
export const S_FIRST_LINE = "Improve the code quality of the files below without changing their behaviour.";

/** The footer of all three prompts, as preregistered (its code block, line for line). */
export function r6Footer(tests, typecheck) {
  return [
    "Keep every exported name and signature of these files. Change other files only as far as this",
    "change needs it.",
    "The tests that cover this code are:",
    ...tests,
    `They must still pass and you must not edit them.${typecheck ? " The type check must still pass." : ""}`,
    "Do not commit. Stop when you are done.",
  ].join("\n");
}

/** The R5 condition an arm starts from. */
export const condOf = (arm) => (arm === "RF" ? "with" : "without");

/** Mean rounded to 0.1, or null for none. */
export const mean = (xs) => (xs.length ? Math.round((xs.reduce((s, x) => s + x, 0) / xs.length) * 10) / 10 : null);

export const R6_RUN_COLUMNS = ["task", "arm", "seq", "status", "attempts", "seconds", "cost_usd", "input_tokens", "output_tokens", "turns", "target_files",
  "start_tests_ok", "changed_files", "added_lines", "deleted_lines", "turn_added", "turn_deleted", "tests_ok", "typecheck_ok", "tests_edited", "score_start", "score_after"];
export const PR_RULE_COLUMNS = ["task", "condition", "target_files", "new_files", "dropped_files", "prompt"];
