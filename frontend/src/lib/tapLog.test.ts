import { describe, it, expect } from "vitest";
import type { Entry } from "../types";
import { loggedOn, tapPayload } from "./tapLog";

const e = (id: number, date: string): Entry => ({ id, date });

describe("loggedOn", () => {
  it("is false with no entries", () => {
    expect(loggedOn([], "2026-11-26")).toBe(false);
  });
  it("finds an entry on that day", () => {
    expect(loggedOn([e(1, "2026-11-25"), e(2, "2026-11-26")], "2026-11-26")).toBe(true);
  });
  it("ignores other days", () => {
    expect(loggedOn([e(1, "2026-11-25"), e(2, "2026-11-27")], "2026-11-26")).toBe(false);
  });
});

describe("tapPayload", () => {
  it("sends only the day", () => {
    expect(tapPayload("2026-11-26")).toEqual({ date: "2026-11-26" });
  });
});
