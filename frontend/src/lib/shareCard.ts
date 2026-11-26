import type { CapsuleTopicData } from "../components/Capsule";
import { addDays, enumerateDays, isoDate, weekdayIndex } from "./dates";
import { buttonColorFor, rampFor, scoreToColor } from "./palette";

// Pure model for the shareable Time Capsule card (components/ShareCard.tsx
// draws it with lib/drawShareCard.ts). Everything the picture shows comes
// from here, so the person's choices decide exactly what leaves the app.

const MONTH_NAMES = [
  "January", "February", "March", "April", "May", "June",
  "July", "August", "September", "October", "November", "December",
];

export interface CardOptions {
  slugs: string[]; // the aspects to include, in Home's order
  showNames: boolean; // name each aspect in the legend (else colour only)
  showNumbers: boolean; // win and day counts
}

export interface CardAspect {
  slug: string;
  name: string;
  color: string; // the aspect's strong shade, for its legend swatch
  count: number; // its wins this month
}

export interface CardDay {
  date: string;
  day: number; // day of the month
  inMonth: boolean;
  future: boolean;
  boxes: string[]; // one colour per win that day, matching the capsule
}

export interface CardModel {
  month: string; // "YYYY-MM"
  title: string; // "November 2026"
  subtitle: string;
  weeks: CardDay[][]; // Monday-first, padded to whole weeks
  aspects: CardAspect[];
  totalWins: number;
  activeDays: number;
}

function plural(n: number, one: string, many: string): string {
  return `${n} ${n === 1 ? one : many}`;
}

/** Everything ticked: the card's starting choices. */
export function defaultOptions(topicsData: CapsuleTopicData[]): CardOptions {
  return { slugs: topicsData.map((d) => d.topic.slug), showNames: true, showNumbers: true };
}

/** The card for a "YYYY-MM" month, showing only the chosen aspects. */
export function cardModel(
  topicsData: CapsuleTopicData[],
  month: string,
  opts: CardOptions,
  today: string,
): CardModel {
  const [y, m] = month.split("-").map(Number);
  const start = `${month}-01`;
  const end = isoDate(new Date(y, m, 0));
  const chosen = topicsData.filter((d) => opts.slugs.includes(d.topic.slug));

  const boxesByDay: Record<string, string[]> = {};
  const aspects: CardAspect[] = chosen.map(({ topic, colorIndex, entries, scoreById }) => {
    const ramp = rampFor(topic, colorIndex);
    let count = 0;
    entries.forEach((e) => {
      if (!e.date || e.date < start || e.date > end) return;
      count++;
      const score = scoreById[e.id];
      (boxesByDay[e.date] ??= []).push(scoreToColor(score == null ? 0.5 : score, ramp));
    });
    return { slug: topic.slug, name: topic.name, color: buttonColorFor(topic, colorIndex), count };
  });

  const gridStart = addDays(start, -weekdayIndex(start));
  const gridEnd = addDays(end, 6 - weekdayIndex(end));
  const days: CardDay[] = enumerateDays(gridStart, gridEnd).map((date) => {
    const inMonth = date >= start && date <= end;
    return {
      date,
      day: Number(date.slice(8)),
      inMonth,
      future: date > today,
      boxes: inMonth ? boxesByDay[date] ?? [] : [],
    };
  });
  const weeks: CardDay[][] = [];
  for (let i = 0; i < days.length; i += 7) weeks.push(days.slice(i, i + 7));

  const totalWins = aspects.reduce((n, a) => n + a.count, 0);
  const activeDays = days.filter((d) => d.boxes.length > 0).length;
  const subtitle = opts.showNumbers
    ? `${plural(totalWins, "small win", "small wins")} across ${plural(activeDays, "day", "days")}`
    : "a month of small wins";

  return {
    month,
    title: `${MONTH_NAMES[m - 1]} ${y}`,
    subtitle,
    weeks,
    aspects,
    totalWins,
    activeDays,
  };
}

/** How many boxes fit in a day cell, and whether to show "+n" for the rest:
 *  up to `capacity` boxes as is; beyond that, capacity - 1 boxes and a
 *  "+n" in the last spot. */
export function fitBoxes(boxes: string[], capacity: number): { shown: string[]; more: number } {
  if (boxes.length <= capacity) return { shown: boxes, more: 0 };
  const keep = Math.max(0, capacity - 1);
  return { shown: boxes.slice(0, keep), more: boxes.length - keep };
}

/** The image's file name, e.g. "small-wins-2026-11.png". */
export function cardFileName(month: string): string {
  return `small-wins-${month}.png`;
}
