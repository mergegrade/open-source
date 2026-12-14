import { test } from "node:test";
import assert from "node:assert/strict";
import { condOf, mean, r6Footer, S_FIRST_LINE } from "./r6-lib.mjs";

test("footer as preregistered, with and without a type check", () => {
  assert.equal(r6Footer(["a.test.ts", "b.test.ts"], true),
    "Keep every exported name and signature of these files. Change other files only as far as this\nchange needs it.\nThe tests that cover this code are:\na.test.ts\nb.test.ts\nThey must still pass and you must not edit them. The type check must still pass.\nDo not commit. Stop when you are done.");
  assert.ok(r6Footer(["a.test.ts"], false).includes("must not edit them.\nDo not commit."));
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
