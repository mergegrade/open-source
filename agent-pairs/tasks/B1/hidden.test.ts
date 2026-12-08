import { describe, expect, it } from "vitest";
import { isAiRulePath, setupFiles, setupPrBody } from "../src/setup/files";

describe("x1 hidden B1", () => {
  it("writes GEMINI.md with the backtick block and lists it", () => {
    const files = setupFiles({}, "main", "https://app.example");
    const gemini = files.find((f) => f.path === "GEMINI.md");
    expect(gemini).toBeDefined();
    expect(gemini!.content).toContain("<!-- mergegrade:rules -->");
    expect(gemini!.content).toContain("`.mergegrade/ai-rules.md`");
    expect(gemini!.content).not.toContain("@.mergegrade");
    expect(isAiRulePath("GEMINI.md")).toBe(true);
    expect(setupPrBody(files, "https://app.example")).toContain("`GEMINI.md`");
    expect(files.some((f) => f.path === "AGENTS.md")).toBe(true);
  });
});
