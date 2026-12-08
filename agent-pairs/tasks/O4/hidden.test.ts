import { describe, expect, it } from "vitest";

import { getInitializedImageElements, isHTMLSVGElement } from "./element/src/image";

const img = (id: string, fileId: string | null, isDeleted = false) => ({ id, type: "image", fileId, isDeleted }) as any;
const get = getInitializedImageElements as unknown as (els: any[], files?: Record<string, unknown>) => { id: string }[];

describe("x1 hidden O4", () => {
  it("leaves out deleted images and, given files, images without a file", () => {
    const els = [img("a", "f1"), img("b", "f2", true), img("c", null), img("d", "f3"), { id: "e", type: "rectangle", isDeleted: false } as any];
    expect(get(els).map((e) => e.id)).toEqual(["a", "d"]);
    expect(get(els, { f3: {} }).map((e) => e.id)).toEqual(["d"]);
    expect(get(els, {}).map((e) => e.id)).toEqual([]);
  });
  it("recognises namespaced svg roots and nothing else", () => {
    const doc = new DOMParser().parseFromString('<svg:svg xmlns:svg="http://www.w3.org/2000/svg"/>', "image/svg+xml");
    expect(isHTMLSVGElement(doc.documentElement)).toBe(true);
    expect(isHTMLSVGElement(document.createElementNS("http://www.w3.org/2000/svg", "svg"))).toBe(true);
    expect(isHTMLSVGElement(document.createElement("my-svg"))).toBe(false);
    expect(isHTMLSVGElement(document.createElement("div"))).toBe(false);
    expect(isHTMLSVGElement(null)).toBe(false);
  });
});
