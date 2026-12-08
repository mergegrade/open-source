import { describe, expect, it } from "vitest";

import { normalizeSVG } from "./element/src/image";

// jsdom's XML documents refuse a late xmlns attribute, so inputs carry it
const withNs = (s: string) => s.replace("<svg", '<svg xmlns="http://www.w3.org/2000/svg"');
const parse = (s: string) => new DOMParser().parseFromString(normalizeSVG(withNs(s)), "image/svg+xml").documentElement;
const attrs = (s: string) => {
  const svg = parse(s);
  return { width: svg.getAttribute("width"), height: svg.getAttribute("height"), viewBox: svg.getAttribute("viewBox") };
};

describe("x1 hidden O1", () => {
  it("reads viewBoxes with commas, negative and decimal numbers", () => {
    expect(attrs('<svg viewBox="-10.5,-20 100.5 50"></svg>')).toEqual({ width: "100.5", height: "50", viewBox: "-10.5,-20 100.5 50" });
    expect(attrs('<svg viewBox="0, 0, 300, 150" width="auto"></svg>')).toMatchObject({ width: "300", height: "150" });
  });
  it("derives a missing side from the aspect ratio, keeping the known one", () => {
    expect(attrs('<svg viewBox="0 0 300 150" width="120"></svg>')).toMatchObject({ width: "120", height: "60" });
    expect(attrs('<svg viewBox="0 0 300 200" height="100%" width="100"></svg>')).toMatchObject({ width: "100", height: "66.67" });
    expect(attrs('<svg viewBox="-5 -5 30 90" height="45"></svg>')).toMatchObject({ width: "15", height: "45" });
  });
  it("keeps the fallbacks without a readable viewBox", () => {
    expect(attrs("<svg></svg>")).toEqual({ width: "50", height: "50", viewBox: "0 0 50 50" });
    expect(attrs('<svg width="80"></svg>')).toEqual({ width: "80", height: "50", viewBox: "0 0 80 50" });
    expect(attrs('<svg width="10" height="20" viewBox="0 0 1 1"></svg>')).toEqual({ width: "10", height: "20", viewBox: "0 0 1 1" });
  });
});
