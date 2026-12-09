import assert from "node:assert/strict";
import { test } from "node:test";
import { level } from "./v3-files.mjs";
import { joinRows } from "./v3-join.mjs";
import { summary } from "./v3-score.mjs";

test("level maps argmax so that Class0 (agree, maintainable) is highest", () => {
  assert.equal(level("[0.7, 0.2, 0.1, 0.0]"), 3);
  assert.equal(level("[0.0, 0.1, 0.2, 0.7]"), 0);
  assert.equal(level("[0.1,0.6,0.2,0.1]"), 2);
  assert.equal(level("{1.2e-008,0.3,0.6,0.1}"), 1);
  assert.throws(() => level("[0.5, 0.5]"));
});

test("summary averages the 8 LLM criteria only", () => {
  const s = summary({ status: "scored", score: 70, lines: 120, criteria: { a: 4, b: 2, file_length: 5, unchecked_casts: 5 } });
  assert.equal(s.llm, 3);
});

test("joinRows leaves unscored files blank", () => {
  const rows = joinRows([{ file: "c001", project: "p" }, { file: "c002", project: "p" }], [{ file: "c001", expert: "2" }, { file: "c002", expert: "1" }], [{ file: "c001", status: "scored", score: 80, llm: 3.5, lines: 90 }, { file: "c002", status: "unscored", lines: 5000 }]);
  assert.equal(rows[0].score, 80);
  assert.equal(rows[1].score, "");
});
