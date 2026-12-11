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

test("j1 plan: drift takes the first 20 by id with the V3 request; J1 sends no language name", async () => {
  const { plan, drifted } = await import("./j1-score.mjs");
  const files = Array.from({ length: 30 }, (_, i) => ({ file: `c${String(30 - i).padStart(3, "0")}` }));
  const d = plan("--drift", files);
  assert.equal(d.files.length, 20);
  assert.equal(d.files[0].file, "c001");
  assert.deepEqual(d.extra, { languageName: "Java" });
  assert.deepEqual(plan("", files).extra, {});
  assert.equal(plan("", files).out, "j1-scores.jsonl");
  assert.deepEqual(drifted([{ file: "c001", score: 50 }, { file: "c002", score: 61 }], [{ file: "c001", score: 50 }, { file: "c002", score: 60 }]), [{ file: "c002", v3: 60, now: 61 }]);
});

test("joinJ1 puts the baseline and the re-worded criteria beside the J1 score", async () => {
  const { joinJ1 } = await import("./j1-join.mjs");
  const rows = joinJ1(
    [{ file: "c001", project: "p" }],
    [{ file: "c001", expert: "2" }],
    [{ file: "c001", status: "scored", score: 70, llm: 3.4, lines: 90, criteria: { types: 4, error_handling: 3, testability: 2, unchecked_casts: 5 } }],
    [{ file: "c001", status: "scored", score: 68, llm: 3.3, lines: 90, criteria: { types: 3.5, error_handling: 3, testability: 2.5, unchecked_casts: 5 } }],
  );
  assert.equal(rows[0].score, 70);
  assert.equal(rows[0].base_score, 68);
  assert.equal(rows[0].types, 4);
  assert.equal(rows[0].base_testability, 2.5);
});
