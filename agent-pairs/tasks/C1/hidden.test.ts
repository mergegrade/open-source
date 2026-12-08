import { describe, expect, it } from "vitest";
import { pct } from "../src/metrics/weekly-markdown";

describe("x1 hidden C1", () => {
  it("rounds to one decimal place", () => {
    expect(pct(48.53)).toBe("48.5%");
    expect(pct(33.333)).toBe("33.3%");
    expect(pct(50)).toBe("50%");
    expect(pct(0)).toBe("0%");
    expect(pct(null)).toBe("–");
  });
});
