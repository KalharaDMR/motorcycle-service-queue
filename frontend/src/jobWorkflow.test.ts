import { describe, expect, it } from "vitest";
import { fromZonedInput, toZonedInput, transitions } from "./jobWorkflow";

describe("job workflow helpers", () => {
  it("converts center-local collection times", () => {
    const instant = fromZonedInput("2027-01-05T14:30", "Asia/Colombo");
    expect(instant).toBe("2027-01-05T09:00:00.000Z");
    expect(toZonedInput(instant, "Asia/Colombo")).toBe("2027-01-05T14:30");
  });

  it("keeps collected jobs terminal", () => {
    expect(transitions.ready).toEqual(["collected"]);
    expect(transitions.collected).toEqual([]);
    expect(transitions.waiting).toEqual(["in_service"]);
  });
});