import assert from "node:assert/strict";
import { test } from "node:test";
import { changeClass, splitTasks, v6Scored } from "./e2-score.mjs";

const run = (model, task, resolved) => ({ model_id: model, task_id: task, resolved: String(resolved) });

test("v6Scored keeps only scored after files", () => {
  const jsonl = [
    { key: "after:m1:t1", status: "scored" },
    { key: "after:m2:t1", status: "unscored" },
    { key: "before:t1", status: "scored" },
  ].map((r) => JSON.stringify(r)).join("\n");
  assert.deepEqual([...v6Scored(jsonl)], ["after:m1:t1"]);
});

test("splitTasks keeps informative tasks only, and is deterministic and disjoint", () => {
  const runs = [];
  for (let t = 0; t < 40; t++) {
    runs.push(run("a", `t${t}`, 1), run("b", `t${t}`, t % 4 === 0 ? 1 : 0));
  }
  runs.push(run("a", "lonely", 1), run("b", "lonely", 0));
  const scored = new Set(runs.filter((r) => !(r.task_id === "lonely" && r.model_id === "b")).map((r) => `after:${r.model_id}:${r.task_id}`));
  const first = splitTasks(runs, scored, 20261213, 15);
  const again = splitTasks(runs, scored, 20261213, 15);
  assert.deepEqual([...first.dev], [...again.dev]);
  assert.equal(first.dev.size, 15);
  assert.equal(first.test.size, 30 - 15); // 10 of 40 tasks are all resolved, "lonely" has one scored run
  assert.ok([...first.dev].every((t) => !first.test.has(t)));
  assert.ok(!first.dev.has("lonely") && !first.test.has("lonely") && !first.dev.has("t0"));
  const other = splitTasks(runs, scored, 7, 15);
  assert.notDeepEqual([...other.dev].sort(), [...first.dev].sort());
});

test("splitTasks reads resolved as the CSV string", () => {
  const runs = [run("a", "t", "1"), run("b", "t", "0")];
  const scored = new Set(["after:a:t", "after:b:t"]);
  assert.equal(splitTasks(runs, scored, 1, 1).dev.size, 1);
});

test("changeClass uses a ±0.10 band", () => {
  assert.equal(changeClass(-0.11), -1);
  assert.equal(changeClass(-0.1), 0);
  assert.equal(changeClass(0), 0);
  assert.equal(changeClass(0.1), 0);
  assert.equal(changeClass(0.5), 1);
});
