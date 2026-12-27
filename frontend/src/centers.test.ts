import { afterEach, describe, expect, it, vi } from "vitest";
import { listCenters, saveCenter } from "./centers";

afterEach(() => vi.unstubAllGlobals());

describe("center API", () => {
  it("loads centers", async () => {
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => [{ id: "pilot" }] });
    vi.stubGlobal("fetch", fetchMock);
    await expect(listCenters()).resolves.toEqual([{ id: "pilot" }]);
    expect(fetchMock).toHaveBeenCalledWith("/api/v1/centers", expect.any(Object));
  });

  it("sends center updates and reports rejected requests", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: false, json: async () => ({ detail: "Center not found" }),
    });
    vi.stubGlobal("fetch", fetchMock);
    const data = { name: "Pilot", time_zone: "Asia/Colombo", daily_intake_limit: 30, bay_count: 6, hours: [] };
    await expect(saveCenter("pilot", data)).rejects.toThrow("Center not found");
    expect(fetchMock).toHaveBeenCalledWith("/api/v1/centers/pilot/settings", expect.objectContaining({
      method: "PUT", body: JSON.stringify(data),
    }));
  });
});