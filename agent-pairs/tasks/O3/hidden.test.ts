import { describe, expect, it } from "vitest";

import { normalizeSVG } from "./element/src/image";

// jsdom's XML documents refuse a late xmlns attribute, so inputs carry it
const withNs = (s: string) => s.replace("<svg", '<svg xmlns="http://www.w3.org/2000/svg"');
const parse = (s: string) => new DOMParser().parseFromString(normalizeSVG(withNs(s)), "image/svg+xml").documentElement;
const attrs = (s: string) => {
  const svg = parse(s);
  return { width: svg.getAttribute("width"), height: svg.getAttribute("height"), viewBox: svg.getAttribute("viewBox") };
};

const out = (s: string) => normalizeSVG(withNs(s));

describe("x1 hidden O3", () => {
  it("removes scripts, foreign objects and event handlers", () => {
    const svg = out('<svg width="10" height="10" onload="alert(1)"><script>alert(2)</script><g ONCLICK="x()"><rect onmouseover="y()" width="5" height="5"/><foreignObject><div>hi</div></foreignObject></g></svg>');
    expect(svg).not.toMatch(/script|alert|foreignObject|onload|onclick|onmouseover/i);
    expect(svg).toContain("<rect");
    expect(svg).toContain('width="5"');
  });
  it("drops javascript links and keeps others", () => {
    const svg = out('<svg xmlns:xlink="http://www.w3.org/1999/xlink" width="10" height="10"><a href="  JavaScript:evil()"><text>a</text></a><a xlink:href="javascript:x"><text>b</text></a><a href="https://example.com"><text>c</text></a><image xlink:href="data:image/png;base64,AA"/></svg>');
    expect(svg).not.toMatch(/javascript/i);
    expect(svg).toContain('href="https://example.com"');
    expect(svg).toContain("data:image/png;base64,AA");
    expect(svg).toContain("<text>a</text>");
  });
  it("keeps the size handling", () => {
    expect(attrs('<svg viewBox="0 0 20 10"><script>x</script></svg>')).toEqual({ width: "20", height: "10", viewBox: "0 0 20 10" });
  });
});
