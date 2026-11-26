import type { Entry } from "../types";

// Pure helpers for a Home tile's one-tap "Did it today" (components/TapLog.tsx).

/** Whether any of `entries` is dated `day` ("YYYY-MM-DD"). */
export function loggedOn(entries: Entry[], day: string): boolean {
  return entries.some((e) => e.date === day);
}

/** The add-entry payload for a one-tap win: just the day. Every field stays
 *  blank, so it reads as a yes and its details can be filled in later. */
export function tapPayload(day: string): { date: string } {
  return { date: day };
}
