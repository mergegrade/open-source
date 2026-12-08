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

const ringCount = (calls: any[][]) => calls.filter((c) => c[0] === "arc").length;

const renderDown = (state?: string, at?: [number, number]) => {
  const { ctx, calls } = fakeContext();
  const [x, y] = at ?? [100, 100];
  renderRemoteCursors({
    context: ctx,
    renderConfig: {
      remotePointerViewportCoords: new Map([["s1", { x, y }]]),
      remotePointerUserStates: new Map(state ? [["s1", state]] : []),
      remotePointerButton: new Map([["s1", "down"]]),
      remotePointerUsernames: new Map([["s1", "Ada"]]),
    } as any,
    appState: { collaborators: new Map(), offsetLeft: 0, offsetTop: 0, theme: "light" } as any,
    normalizedWidth: 1000,
    normalizedHeight: 1000,
  });
  return calls;
};

describe("x1 hidden M4", () => {
  it("labels idle and away collaborators", () => {
    expect(texts(render({ states: [["s1", "idle"]] }))).toEqual(["Ada (idle)"]);
    expect(texts(render({ states: [["s1", "away"]] }))).toEqual(["Ada (away)"]);
    expect(texts(render({ states: [["s1", "active"]] }))).toEqual(["Ada"]);
    expect(texts(render())).toEqual(["Ada"]);
  });
  it("draws the click ring only for active pointers", () => {
    expect(ringCount(renderDown())).toBe(2);
    expect(ringCount(renderDown("active"))).toBe(2);
    expect(ringCount(renderDown("idle"))).toBe(0);
    expect(ringCount(renderDown("away"))).toBe(0);
    expect(ringCount(renderDown(undefined, [-50, 100]))).toBe(0);
  });
});
