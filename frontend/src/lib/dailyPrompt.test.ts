import { describe, it, expect } from "vitest";
import { shouldPrompt, promptedDay, markPrompted } from "./dailyPrompt";

const base = { topicCount: 3, loggedToday: false, promptedDay: null, today: "2026-11-26" };

describe("shouldPrompt", () => {
  it("opens on the first visit of a day with nothing logged", () => {
    expect(shouldPrompt(base)).toBe(true);
    expect(shouldPrompt({ ...base, promptedDay: "2026-11-25" })).toBe(true);
  });
  it("stays shut once today has a win", () => {
    expect(shouldPrompt({ ...base, loggedToday: true })).toBe(false);
  });
  it("opens only once a day", () => {
    expect(shouldPrompt({ ...base, promptedDay: "2026-11-26" })).toBe(false);
  });
  it("waits until there are aspects to log to", () => {
    expect(shouldPrompt({ ...base, topicCount: 0 })).toBe(false);
  });
});

function memoryStorage(): Storage {
  const m = new Map<string, string>();
  return {
    getItem: (k) => m.get(k) ?? null,
    setItem: (k, v) => void m.set(k, v),
    removeItem: (k) => void m.delete(k),
    clear: () => m.clear(),
    key: () => null,
    get length() {
      return m.size;
    },
  };
}

describe("promptedDay / markPrompted", () => {
  it("round-trips the day", () => {
    const s = memoryStorage();
    expect(promptedDay(s)).toBe(null);
    markPrompted(s, "2026-11-26");
    expect(promptedDay(s)).toBe("2026-11-26");
  });
  it("tolerates no storage or storage that throws", () => {
    expect(promptedDay(null)).toBe(null);
    markPrompted(null, "2026-11-26");
    const broken = {
      getItem: () => {
        throw new Error("blocked");
      },
      setItem: () => {
        throw new Error("full");
      },
    } as unknown as Storage;
    expect(promptedDay(broken)).toBe(null);
    expect(() => markPrompted(broken, "2026-11-26")).not.toThrow();
  });
});
