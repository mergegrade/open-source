import { test } from "node:test";
import assert from "node:assert/strict";
import { condOf, denials, mean, r6Footer, R6_RUN_COLUMNS, S_FIRST_LINE, UNATTENDED } from "./r6-lib.mjs";

test("footer as preregistered, with and without a type check", () => {
  assert.equal(r6Footer(["a.test.ts", "b.test.ts"], true),
    "Keep every exported name and signature of these files. Change other files only as far as this\nchange needs it.\nThe tests that cover this code are:\na.test.ts\nb.test.ts\nThey must still pass and you must not edit them. The type check must still pass.\nDo not commit. Stop when you are done.\nThis run is unattended: nobody can approve anything. Edit files with the Edit and Write tools; the only commands you can run are the test and type-check commands.");
  assert.ok(r6Footer(["a.test.ts"], false).includes("must not edit them.\nDo not commit. Stop when you are done.\n" + UNATTENDED));
  assert.ok(r6Footer(["a.test.ts"], false).endsWith(UNATTENDED));
});

test("arms start from the right R5 condition", () => {
  assert.deepEqual(["F", "S", "RF"].map(condOf), ["without", "without", "with"]);
});

test("S's first line is W4's generic instruction for files", () => {
  assert.equal(S_FIRST_LINE, "Improve the code quality of the files below without changing their behaviour.");
});

test("mean", () => {
  assert.equal(mean([]), null);
  assert.equal(mean([60, 65.04]), 62.5);
});

const ev = (o) => JSON.stringify(o);
const use = (id) => ev({ type: "assistant", message: { content: [{ type: "tool_use", id, name: "Bash", input: {} }] } });
const res = (ids) => ev({ type: "result", permission_denials: ids.map((tool_use_id) => ({ tool_name: "Bash", tool_use_id })) });

test("denied calls and a blocked ending (Amendment 1)", () => {
  assert.deepEqual(denials([use("a"), use("b"), res(["b"])].join("\n")), { denied_calls: 1, ended_blocked: 1 });
  assert.deepEqual(denials([use("a"), use("b"), res(["a"])].join("\n")), { denied_calls: 1, ended_blocked: 0 });
  assert.deepEqual(denials([use("a"), res([])].join("\n")), { denied_calls: 0, ended_blocked: 0 });
  assert.deepEqual(denials(""), { denied_calls: 0, ended_blocked: 0 });
  assert.deepEqual(R6_RUN_COLUMNS.slice(-2), ["denied_calls", "ended_blocked"]);
});
