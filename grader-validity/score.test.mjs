import assert from "node:assert/strict";
import { test } from "node:test";
import { mismatches, plan } from "./score.mjs";
import { rng } from "./sample.mjs";

test("plan: originals five times, applicable variants once, seeded order", () => {
  const sample = [{ id: "f1" }, { id: "f2" }];
  const manifest = [
    { id: "f1", kind: "D1", applicable: "1" },
    { id: "f2", kind: "D1", applicable: "0" },
  ];
  const a = plan(sample, manifest, rng(3));
  assert.equal(a.length, 11);
  assert.deepEqual(a, plan(sample, manifest, rng(3)));
});

test("mismatches compares sha256", () => {
  const m = [{ id: "f1", kind: "D1", sha256: "2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824" }];
  assert.deepEqual(mismatches(m, () => "hello"), []);
  assert.deepEqual(mismatches(m, () => "x"), ["f1/D1"]);
});
