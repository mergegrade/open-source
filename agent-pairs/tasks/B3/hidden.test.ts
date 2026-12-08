import { describe, expect, it } from "vitest";
import { PYTHON_MANIFESTS, projectLanguages } from "../src/setup/files";

describe("x1 hidden B3", () => {
  it("detects Python from uv.lock or poetry.lock", () => {
    expect(projectLanguages((p) => p === "uv.lock")).toEqual(["python"]);
    expect(projectLanguages((p) => p === "poetry.lock")).toEqual(["python"]);
    expect(projectLanguages((p) => p === "package.json" || p === "pyproject.toml")).toEqual(["javascript", "python"]);
    expect(PYTHON_MANIFESTS).toContain("uv.lock");
  });
});
