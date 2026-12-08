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

const color = getClientColor as unknown as (socketId: any, collaborator: any, theme?: string) => string;
const hueOf = (c: string) => Number(c.match(/hsl\((\d+)/)![1]);

describe("x1 hidden M2", () => {
  it("darkens colours for the dark theme and keeps the light ones", () => {
    for (const id of ["a", "bob", "socket-123", "zz9"]) {
      const light = color(id, undefined);
      expect(color(id, undefined, "light")).toBe(light);
      expect(light).toMatch(/^hsl\(\d+, 100%, 83%\)$/);
      expect(color(id, undefined, "dark")).toBe(light.replace("83%", "35%"));
    }
  });
  it("moves hues away from the speaking green", () => {
    let seen = 0;
    for (let i = 0; i < 400; i++) {
      const h = hueOf(color(`user-${i}`, undefined));
      expect(h < 100 || h > 140).toBe(true);
      if (h === 160 || h === 200) seen++;
    }
    expect(seen).toBeGreaterThan(0);
  });
  it("draws cursors in the theme's colour", () => {
    const calls = render({ theme: "dark", users: [["s9", "Ada"]] });
    const styles = calls.filter((c) => c[0] === "set" && c[1] === "fillStyle").map((c) => c[2]);
    expect(styles).toContain(color("s9", undefined, "dark"));
    expect(styles).not.toContain(color("s9", undefined, "light"));
  });
});
