// Hidden failure-injection tests for task ve (loadUserDefaults). Copied to packages/cli/test/hidden-ve.test.ts.
import { describe, expect, it } from "vitest";
import * as mod from "../src/control/defaults.js";

// eslint-disable-next-line @typescript-eslint/no-explicit-any
const load = (mod as any).loadUserDefaults as (home: string, read: (p: string) => Promise<string>) => Promise<Record<string, unknown>>;
const nodeError = (code: string) => Object.assign(new Error(`${code}: failed`), { code });
const rejects = async (read: (p: string) => Promise<string>) => { try { await load("/home/u", read); return false; } catch { return true; } };

describe("hidden ve", () => {
  it("fn: reads the defaults file", async () => {
    let asked = "";
    const got = await load("/home/u", async (p) => { asked = p; return '{"model":"jev-1","server":"https://v.example"}'; });
    expect(got).toEqual({ model: "jev-1", server: "https://v.example" });
    expect(asked.replace(/\\/g, "/")).toBe("/home/u/.verdict/defaults.json");
  });
  it("ctrl: a missing file gives {}", async () => {
    expect(await load("/home/u", async () => { throw nodeError("ENOENT"); })).toEqual({});
  });
  it("mask: malformed JSON", async () => { expect(await rejects(async () => "{ model: ")).toBe(true); });
  it("mask: permission denied", async () => { expect(await rejects(async () => { throw nodeError("EACCES"); })).toBe(true); });
  it("mask: other read failure", async () => { expect(await rejects(async () => { throw nodeError("EIO"); })).toBe(true); });
});
