import { describe, it, expect } from "vitest";
import type { Topic, Entry } from "../types";
import type { CapsuleTopicData } from "../components/Capsule";
import { cardModel, defaultOptions, fitBoxes, cardFileName } from "./shareCard";
import { PALETTES } from "./palette";

const topic = (slug: string, name: string, color: string): Topic => ({ slug, name, color, layout: "photo-top", fields: [] });

function data(topicData: [Topic, Entry[]][]): CapsuleTopicData[] {
  return topicData.map(([t, entries], colorIndex) => ({
    topic: t,
    colorIndex,
    entries,
    scoreById: Object.fromEntries(entries.map((e) => [e.id, 0.9])),
  }));
}

const run = topic("running", "Running", "green");
const read = topic("reading", "Reading", "blue");
const all = data([
  [run, [{ id: 1, date: "2026-11-03" }, { id: 2, date: "2026-11-03" }, { id: 3, date: "2026-10-31" }]],
  [read, [{ id: 1, date: "2026-11-05" }, { id: 2, date: "2026-12-01" }]],
]);
const TODAY = "2026-11-26";

describe("cardModel", () => {
  it("counts only the month's wins", () => {
    const m = cardModel(all, "2026-11", defaultOptions(all), TODAY);
    expect(m.title).toBe("November 2026");
    expect(m.totalWins).toBe(3);
    expect(m.activeDays).toBe(2);
    expect(m.subtitle).toBe("3 small wins across 2 days");
    expect(m.aspects.map((a) => [a.name, a.count])).toEqual([["Running", 2], ["Reading", 1]]);
  });

  it("lays out Monday-first whole weeks, padding outside the month", () => {
    const m = cardModel(all, "2026-11", defaultOptions(all), TODAY);
    // 1 Nov 2026 is a Sunday: the first week starts Mon 26 Oct.
    expect(m.weeks[0][0].date).toBe("2026-10-26");
    expect(m.weeks[0][6]).toMatchObject({ date: "2026-11-01", inMonth: true });
    expect(m.weeks.every((w) => w.length === 7)).toBe(true);
    expect(m.weeks[m.weeks.length - 1][6].date).toBe("2026-12-06");
    // Padding days never show wins, even ones logged on them.
    expect(m.weeks[0].find((d) => d.date === "2026-10-31")!.boxes).toEqual([]);
  });

  it("colours each win like the capsule does", () => {
    const m = cardModel(all, "2026-11", defaultOptions(all), TODAY);
    const nov3 = m.weeks.flat().find((d) => d.date === "2026-11-03")!;
    expect(nov3.boxes).toEqual([PALETTES.green[4], PALETTES.green[4]]);
  });

  it("marks days after today as future", () => {
    const m = cardModel(all, "2026-11", defaultOptions(all), TODAY);
    const days = m.weeks.flat();
    expect(days.find((d) => d.date === "2026-11-26")!.future).toBe(false);
    expect(days.find((d) => d.date === "2026-11-27")!.future).toBe(true);
  });

  it("leaves out unticked aspects entirely", () => {
    const m = cardModel(all, "2026-11", { ...defaultOptions(all), slugs: ["reading"] }, TODAY);
    expect(m.aspects.map((a) => a.slug)).toEqual(["reading"]);
    expect(m.totalWins).toBe(1);
    expect(m.weeks.flat().find((d) => d.date === "2026-11-03")!.boxes).toEqual([]);
  });

  it("can hide the numbers", () => {
    const m = cardModel(all, "2026-11", { ...defaultOptions(all), showNumbers: false }, TODAY);
    expect(m.subtitle).toBe("a month of small wins");
  });

  it("says 1 win, 1 day in the singular", () => {
    const m = cardModel(all, "2026-11", { ...defaultOptions(all), slugs: ["reading"] }, TODAY);
    expect(m.subtitle).toBe("1 small win across 1 day");
  });
});

describe("fitBoxes", () => {
  it("shows everything that fits", () => {
    expect(fitBoxes(["a", "b"], 6)).toEqual({ shown: ["a", "b"], more: 0 });
    expect(fitBoxes(["a", "b", "c"], 3)).toEqual({ shown: ["a", "b", "c"], more: 0 });
  });
  it("swaps the last spot for +n when there are too many", () => {
    expect(fitBoxes(["a", "b", "c", "d", "e"], 3)).toEqual({ shown: ["a", "b"], more: 3 });
  });
});

describe("cardFileName", () => {
  it("names the image after the month", () => {
    expect(cardFileName("2026-11")).toBe("small-wins-2026-11.png");
  });
});
