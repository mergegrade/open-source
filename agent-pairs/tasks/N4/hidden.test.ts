import { describe, expect, it } from "vitest";

import { getElementsInAtomicUnit } from "./excalidraw/components/Stats/utils";

const el = (id: string, version: number, isDeleted = false) => ({ id, version, isDeleted }) as any;
const mapOf = (...els: any[]) => new Map(els.map((e) => [e.id, e])) as any;
const ids = (r: { original: any; latest: any }[]) => r.map((p) => [p.original.id, p.original.version, p.latest.version]);

describe("x1 hidden N4", () => {
  it("orders pairs by the latest map and skips deleted or missing elements", () => {
    const latest = mapOf(el("c", 2), el("a", 2), el("gone", 2, true), el("b", 2));
    const original = mapOf(el("a", 1), el("b", 1), el("c", 1), el("gone", 1));
    const unit = { b: true, a: true, gone: true, missing: true, c: true } as const;
    expect(ids(getElementsInAtomicUnit(unit, latest, original))).toEqual([["c", 1, 2], ["a", 1, 2], ["b", 1, 2]]);
  });
  it("falls back to the latest version when the original is missing", () => {
    const latest = mapOf(el("x", 5), el("y", 3));
    const original = mapOf(el("y", 1));
    expect(ids(getElementsInAtomicUnit({ y: true, x: true }, latest, original))).toEqual([["x", 5, 5], ["y", 1, 3]]);
    expect(ids(getElementsInAtomicUnit({ y: true, x: true }, latest))).toEqual([["x", 5, 5], ["y", 3, 3]]);
  });
});
