import { describe, expect, it } from "vitest";

import { normalizeSVG } from "./element/src/image";

// jsdom's XML documents refuse a late xmlns attribute, so inputs carry it
const withNs = (s: string) => s.replace("<svg", '<svg xmlns="http://www.w3.org/2000/svg"');
const parse = (s: string) => new DOMParser().parseFromString(normalizeSVG(withNs(s)), "image/svg+xml").documentElement;
const attrs = (s: string) => {
  const svg = parse(s);
  return { width: svg.getAttribute("width"), height: svg.getAttribute("height"), viewBox: svg.getAttribute("viewBox") };
};

describe("x1 hidden O2", () => {
  it("converts absolute units to pixels and writes them back", () => {
    expect(attrs('<svg width="120px" height="2in"></svg>')).toEqual({ width: "120", height: "192", viewBox: "0 0 120 192" });
    expect(attrs('<svg width="12pt" height="1pc"></svg>')).toEqual({ width: "16", height: "16", viewBox: "0 0 16 16" });
    expect(attrs('<svg width="1cm" height="10mm"></svg>')).toEqual({ width: "37.8", height: "37.8", viewBox: "0 0 37.8 37.8" });
    expect(attrs('<svg width="2.5em" height="1rem" viewBox="0 0 5 5"></svg>')).toEqual({ width: "40", height: "16", viewBox: "0 0 5 5" });
  });
  it("treats other units like missing sizes and keeps unitless numbers", () => {
    expect(attrs('<svg width="10vw" height="30" viewBox="0 0 70 80"></svg>')).toMatchObject({ width: "70", height: "80" });
    expect(attrs('<svg width="33" height="44"></svg>')).toEqual({ width: "33", height: "44", viewBox: "0 0 33 44" });
    expect(attrs('<svg width="50%" height="1in"></svg>')).toMatchObject({ width: "50", height: "96" });
  });
});
