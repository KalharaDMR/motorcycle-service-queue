import { afterEach, describe, expect, it, vi } from "vitest";
import { getHealth } from "./health";

afterEach(() => vi.unstubAllGlobals());

describe("getHealth", () => {
  it("accepts a healthy API response", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ status: "ok" }),
    }));
    await expect(getHealth()).resolves.toBeUndefined();
  });

  it("reports an unavailable API", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: false }));
    await expect(getHealth()).rejects.toThrow("API unavailable");
  });
});