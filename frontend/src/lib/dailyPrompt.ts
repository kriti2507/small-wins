// The daily "What went right today?" prompt (components/DailyPrompt.tsx):
// it opens the first time Home loads each day while nothing is logged for
// today, until it's answered or waved off.

const KEY = "small-wins-prompted";

/** Whether to open the prompt: the account has aspects, nothing is logged
 *  for `today` yet, and it hasn't already been shown today. */
export function shouldPrompt(opts: {
  topicCount: number;
  loggedToday: boolean;
  promptedDay: string | null;
  today: string;
}): boolean {
  return opts.topicCount > 0 && !opts.loggedToday && opts.promptedDay !== opts.today;
}

/** The last day ("YYYY-MM-DD") the prompt was shown on this device. */
export function promptedDay(storage: Storage | null): string | null {
  try {
    return storage ? storage.getItem(KEY) : null;
  } catch {
    return null;
  }
}

/** Remember that today's prompt has been shown, so it opens once a day. */
export function markPrompted(storage: Storage | null, today: string) {
  try {
    storage?.setItem(KEY, today);
  } catch {
    // storage full or blocked: it may just show again on the next load
  }
}
