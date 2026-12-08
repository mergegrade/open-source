import { describe, expect, it } from "vitest";

import { isPropertyEditable } from "./excalidraw/components/Stats/utils";

const el = (over: Record<string, unknown>) => ({ type: "rectangle", locked: false, ...over }) as any;

describe("x1 hidden N3", () => {
  it("makes nothing editable on a locked element", () => {
    for (const p of ["x", "y", "width", "height", "angle", "fontSize"]) {
      expect(isPropertyEditable(el({ locked: true, type: "text" }), p as any)).toBe(false);
    }
  });
  it("blocks the angle of frames and elbow arrows only", () => {
    expect(isPropertyEditable(el({ type: "frame" }), "angle")).toBe(false);
    expect(isPropertyEditable(el({ type: "magicframe" }), "angle")).toBe(false);
    expect(isPropertyEditable(el({ type: "arrow", elbowed: true }), "angle")).toBe(false);
    expect(isPropertyEditable(el({ type: "arrow", elbowed: false }), "angle")).toBe(true);
    expect(isPropertyEditable(el({ type: "rectangle" }), "angle")).toBe(true);
    expect(isPropertyEditable(el({ type: "frame" }), "width")).toBe(true);
  });
  it("allows the font size only for text", () => {
    expect(isPropertyEditable(el({ type: "text" }), "fontSize" as any)).toBe(true);
    expect(isPropertyEditable(el({ type: "rectangle" }), "fontSize" as any)).toBe(false);
    expect(isPropertyEditable(el({ type: "arrow" }), "fontSize" as any)).toBe(false);
    expect(isPropertyEditable(el({ type: "rectangle" }), "x")).toBe(true);
  });
});
