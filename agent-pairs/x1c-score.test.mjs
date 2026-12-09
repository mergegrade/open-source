import { test } from "node:test";
import assert from "node:assert/strict";
import { keepDecision, parseCsv, scoringOrder } from "./x1c-score.mjs";

test("scoringOrder is a fixed permutation for the seed", () => {
  const xs = Array.from({ length: 20 }, (_, i) => i);
  const a = scoringOrder(xs);
  assert.deepEqual(a, scoringOrder(xs));
  assert.deepEqual([...a].sort((x, y) => x - y), xs);
  assert.notDeepEqual(a, xs);
});

test("parseCsv reads rows by header", () => {
  assert.deepEqual(parseCsv("a,b\n1,2\n"), [{ a: "1", b: "2" }]);
});

const row = (o) => ({ repo: "r/a", path: "src/x.ts", scoreBefore: 60, scoreAfter: 75, commentsBefore: 20, commentsAfter: 21, ...o });

test("keepDecision applies gap, comments, repo cap and same path in order", () => {
  assert.equal(keepDecision(row(), []), "");
  assert.equal(keepDecision(row({ scoreAfter: 65 }), []), "gap");
  assert.equal(keepDecision(row({ scoreAfter: 45 }), []), "");
  assert.equal(keepDecision(row({ commentsAfter: 40 }), []), "comments");
  assert.equal(keepDecision(row({ commentsBefore: 2, commentsAfter: 6 }), []), "");
  assert.equal(keepDecision(row(), [row({ path: "a" }), row({ path: "b" }), row({ path: "c" })]), "repo cap");
  assert.equal(keepDecision(row(), [row()]), "same path");
});
