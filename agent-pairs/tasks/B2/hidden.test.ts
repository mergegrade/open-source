import { describe, expect, it } from "vitest";
import { withRulesBlock } from "../src/setup/files";

describe("x1 hidden B2", () => {
  it("replaces an unterminated block to the end of the file", () => {
    expect(withRulesBlock("# Agents\n\nUse pnpm.\n<!-- mergegrade:rules -->\nold rules\nmore", "BLOCK")).toBe("# Agents\n\nUse pnpm.\nBLOCK\n");
    expect(withRulesBlock("x\n<!-- mergegrade:rules -->\nold\n<!-- /mergegrade:rules -->\ny", "BLOCK")).toBe("x\nBLOCK\ny");
    expect(withRulesBlock(null, "BLOCK")).toBe("BLOCK\n");
  });
});
