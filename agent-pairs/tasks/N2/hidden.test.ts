import { describe, expect, it } from "vitest";

import { getAtomicUnits } from "./excalidraw/components/Stats/utils";

const el = (id: string, groupIds: string[] = [], isDeleted = false) => ({ id, groupIds, isDeleted }) as any;
const units = (elements: any[], selected: string[]) =>
  getAtomicUnits(elements, { selectedGroupIds: Object.fromEntries(selected.map((g) => [g, true])) } as any).map((u) => Object.keys(u));

describe("x1 hidden N2", () => {
  it("puts each element in one unit only, first selected group first", () => {
    const elements = [el("a", ["inner", "outer"]), el("b", ["outer"]), el("c", ["inner", "outer"]), el("d")];
    expect(units(elements, ["inner", "outer"])).toEqual([["a", "c"], ["b"], ["d"]]);
    expect(units(elements, ["outer", "inner"])).toEqual([["a", "b", "c"], ["d"]]);
  });
  it("keeps grouped elements outside the selected groups as single units", () => {
    const elements = [el("x", ["g1"]), el("y", ["g2"]), el("z")];
    expect(units(elements, ["g1"])).toEqual([["x"], ["y"], ["z"]]);
    expect(units(elements, [])).toEqual([["x"], ["y"], ["z"]]);
  });
  it("leaves deleted elements and empty units out", () => {
    const elements = [el("a", ["g"], true), el("b", ["g"], true), el("c", [], true), el("d", ["h"])];
    expect(units(elements, ["g", "h"])).toEqual([["d"]]);
  });
});
