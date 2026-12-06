import assert from "node:assert/strict";
import { test } from "node:test";
import { collectPatterns } from "./12-patterns.mjs";
import { countPatterns, patternsMarkdown } from "./patterns.mjs";

test("JS/TS handlers: empty, comment-only, log-only and real", () => {
  const source = [
    "try { a() } catch (e) {}",
    "try { b() } catch { /* ignore */ }",
    "try { c() } catch (err: unknown) { console.error(err); }",
    "try { d() } catch (e) { throw new Wrapped(e) }",
  ].join("\n");
  assert.deepEqual(countPatterns("x.ts", source), { handlers: 4, dummy: 2, logOnly: 1, broad: 0 });
});

test("Python excepts: bare, broad, pass and log-only", () => {
  const source = [
    "try:\n    a()\nexcept:\n    pass",
    "try:\n    b()\nexcept Exception as e:\n    logger.warning(e)",
    "try:\n    c()\nexcept (ValueError, KeyError):\n    raise Other()",
    "try:\n    d()\nexcept BaseException:  # last resort\n    ...",
    "",
  ].join("\n");
  assert.deepEqual(countPatterns("x.py", source), { handlers: 4, dummy: 2, logOnly: 1, broad: 3 });
});

test("sources are fetched once per blob and decoded", async () => {
  let calls = 0;
  const get = async () => {
    calls++;
    return { encoding: "base64", content: Buffer.from("try { x() } catch (e) {}").toString("base64") };
  };
  const rows = await collectPatterns(get, [{ repo: "o/r", path: "a.ts", blob: "b1" }, { repo: "o/r", path: "copy/a.ts", blob: "b1" }]);
  assert.equal(calls, 1);
  assert.deepEqual(rows[1], { repo: "o/r", path: "copy/a.ts", handlers: 1, dummy: 1, logOnly: 0, broad: 0 });
});

test("the page reports each pre-named pattern", () => {
  const files = [];
  for (let i = 0; i < 300; i++) {
    const dummy = i % 4 === 0 ? 1 : 0;
    files.push({ repo: i % 2 ? "o/a" : "o/b", python: i % 3 === 0, fixed: (dummy && i % 8 === 0) || i % 7 === 0 ? 1 : 0, logLines: Math.log(20 + (i % 9) * 15), logPrior: Math.log1p(i % 4), handlers: 2, dummy, logOnly: i % 5 === 0 ? 1 : 0, broad: i % 9 === 0 ? 1 : 0, errorHandling: 2 + (i % 3) });
  }
  const page = patternsMarkdown(files);
  assert.match(page, /\| Any empty or comment-only handler \| 300 \| 75 \|/);
  assert.match(page, /Python: bare or broad except/);
});
