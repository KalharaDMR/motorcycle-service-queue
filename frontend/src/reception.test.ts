import { afterEach, describe, expect, it, vi } from "vitest";
import { checkIn, getBoard } from "./reception";

afterEach(() => vi.unstubAllGlobals());

describe("reception requests", () => {
  it("loads a board for the selected date", async () => {
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => ({ queues: [] }) });
    vi.stubGlobal("fetch", fetchMock);
    await expect(getBoard("pilot", "2026-12-28")).resolves.toEqual({ queues: [] });
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/v1/centers/pilot/daily-board?date=2026-12-28", expect.any(Object),
    );
  });

  it("submits a check-in", async () => {
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => ({ queue_number: 1 }) });
    vi.stubGlobal("fetch", fetchMock);
    await expect(checkIn("pilot", "reference")).resolves.toEqual({ queue_number: 1 });
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/v1/centers/pilot/appointments/reference/check-in", expect.objectContaining({ method: "POST" }),
    );
  });
});