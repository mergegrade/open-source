import { test } from "node:test";
import assert from "node:assert/strict";
import { ccFromMessage, lineCount } from "./h20-measure.mjs";
import { parseCsv, rawUrl } from "./h20-fetch.mjs";

test("complexity value from the sonarjs message", () => {
  assert.equal(ccFromMessage("Refactor this function to reduce its Cognitive Complexity from 23 to the 0 allowed."), 23);
  assert.equal(ccFromMessage("other"), null);
});
test("line count ignores one final newline", () => {
  assert.equal(lineCount("a\nb\n"), 2);
  assert.equal(lineCount("a\r\nb"), 2);
  assert.equal(lineCount(""), 0);
});
test("csv with quotes and raw url encoding", () => {
  assert.deepEqual(parseCsv('repo,sha,path\no/r,abc,"a,b/c d.ts"\n'), [{ repo: "o/r", sha: "abc", path: "a,b/c d.ts" }]);
  assert.equal(rawUrl({ repo: "o/r", sha: "abc", path: "x/[id].ts" }), "https://raw.githubusercontent.com/o/r/abc/x/%5Bid%5D.ts");
});
