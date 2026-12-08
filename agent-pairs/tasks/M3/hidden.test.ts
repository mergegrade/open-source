import { describe, expect, it } from "vitest";

import { getClientColor, getNameInitial, renderRemoteCursors } from "./excalidraw/clients";

/** A canvas context that records every call and property assignment. */
const fakeContext = () => {
  const calls: any[][] = [];
  const state: Record<string | symbol, unknown> = {};
  const ctx: any = new Proxy(state, {
    get(target, prop) {
      if (prop in target) return target[prop];
      if (prop === "measureText") return (s: string) => ({ width: s.length * 6, actualBoundingBoxAscent: 9, actualBoundingBoxDescent: 3 });
      return (...args: unknown[]) => calls.push([prop, ...args]);
    },
    set(target, prop, value) {
      calls.push(["set", prop, value]);
      target[prop] = value;
      return true;
    },
  });
  return { ctx, calls };
};

const render = (opts: { users?: [string, string][]; states?: [string, string][]; theme?: string; collaborators?: [string, any][]; at?: [number, number] } = {}) => {
  const { ctx, calls } = fakeContext();
  const [x, y] = opts.at ?? [100, 100];
  const ids = (opts.users ?? [["s1", "Ada"]]).map(([id]) => id);
  renderRemoteCursors({
    context: ctx,
    renderConfig: {
      remotePointerViewportCoords: new Map(ids.map((id) => [id, { x, y }])),
      remotePointerUserStates: new Map(opts.states ?? []),
      remotePointerButton: new Map(),
      remotePointerUsernames: new Map(opts.users ?? [["s1", "Ada"]]),
    } as any,
    appState: { collaborators: new Map(opts.collaborators ?? []), offsetLeft: 0, offsetTop: 0, theme: opts.theme ?? "light" } as any,
    normalizedWidth: 1000,
    normalizedHeight: 1000,
  });
  return calls;
};
const texts = (calls: any[][]) => calls.filter((c) => c[0] === "fillText").map((c) => c[1]);

describe("x1 hidden M3", () => {
  it("cuts long names to 19 characters and an ellipsis", () => {
    expect(texts(render({ users: [["s1", "Bartholomew Montgomery-Smythe"]] }))).toEqual(["Bartholomew Montgom…"]);
    expect(texts(render({ users: [["s1", "😀".repeat(25)]] }))).toEqual(["😀".repeat(19) + "…"]);
    expect(texts(render({ users: [["s1", "x".repeat(20)]] }))).toEqual(["x".repeat(20)]);
  });
  it("trims names and skips blank ones", () => {
    expect(texts(render({ users: [["s1", "  Ada  "]] }))).toEqual(["Ada"]);
    expect(texts(render({ users: [["s1", "   "]] }))).toEqual([]);
    const calls = render({ users: [["s1", " \t "]] });
    expect(calls.some((c) => c[0] === "roundRect")).toBe(false);
  });
  it("sizes the label box for the drawn text", () => {
    const calls = render({ users: [["s1", "y".repeat(40)]] });
    const box = calls.find((c) => c[0] === "roundRect")!;
    // measureText gives 6px per character in this fake; 20 characters are drawn
    expect(box[3]).toBe(20 * 6 + 2 + 5 * 2 + 2);
  });
});
