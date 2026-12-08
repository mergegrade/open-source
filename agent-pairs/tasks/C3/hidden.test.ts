import { describe, expect, it } from "vitest";
import { mrrLine } from "../src/metrics/weekly-markdown";

const base = { startMrr: 0, endMrr: 2200, newMrr: 2200, expansion: 0, contraction: 0, churned: 0, grossChurn: null, netChurn: null };

describe("x1 hidden C3", () => {
  it("lists only the moves that happened", () => {
    expect(mrrLine(base)).toBe("MRR: 주초 US$0.00 → 주말 US$22.00 (신규 +US$22.00), 총 MRR 이탈 –, 순 MRR 이탈 –");
    expect(mrrLine({ ...base, newMrr: 0, startMrr: 2200, churned: 2200, endMrr: 0, grossChurn: 100, netChurn: 100 })).toBe("MRR: 주초 US$22.00 → 주말 US$0.00 (이탈 −US$22.00), 총 MRR 이탈 100%, 순 MRR 이탈 100%");
    expect(mrrLine({ ...base, newMrr: 0, startMrr: 2200, endMrr: 2200, grossChurn: 0, netChurn: 0 })).toBe("MRR: 주초 US$22.00 → 주말 US$22.00 (변동 없음), 총 MRR 이탈 0%, 순 MRR 이탈 0%");
  });
});
