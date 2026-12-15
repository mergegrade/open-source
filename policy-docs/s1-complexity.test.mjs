import assert from "node:assert/strict";
import { mkdirSync, mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { filesUnder, runOf } from "./s1-complexity.mjs";

test("run folders are <task>-<arm>", () => {
  assert.deepEqual(runOf("U07-C"), { task: "U07", arm: "C" });
  assert.deepEqual(runOf("smoke-1-N"), { task: "smoke-1", arm: "N" });
  assert.equal(runOf("U07-X"), null);
});

test("files under a folder are listed with their relative paths; a missing folder has none", () => {
  const dir = mkdtempSync(join(tmpdir(), "s1c-"));
  mkdirSync(join(dir, "src", "deep"), { recursive: true });
  writeFileSync(join(dir, "src", "b.ts"), "");
  writeFileSync(join(dir, "src", "deep", "a.ts"), "");
  assert.deepEqual(filesUnder(dir), [join("src", "b.ts"), join("src", "deep", "a.ts")]);
  assert.deepEqual(filesUnder(join(dir, "none")), []);
});
