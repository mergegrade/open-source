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

describe("x1 hidden M1", () => {
  it("returns up to two initials", () => {
    expect(getNameInitial("Ada Lovelace")).toBe("AL");
    expect(getNameInitial("  grace   brewster  hopper ")).toBe("GH");
    expect(getNameInitial("jean-luc picard")).toBe("JP");
    expect(getNameInitial("linus")).toBe("L");
    expect(getNameInitial("@ada @lovelace")).toBe("AL");
    expect(getNameInitial("@solo")).toBe("S");
  });
  it("keeps astral characters whole and falls back to ?", () => {
    expect(getNameInitial("😀 smile")).toBe("😀S");
    expect(getNameInitial("𝒜lpha")).toBe("𝒜");
    expect(getNameInitial("")).toBe("?");
    expect(getNameInitial("   ")).toBe("?");
    expect(getNameInitial(null)).toBe("?");
    expect(getNameInitial("@")).toBe("?");
  });
});
