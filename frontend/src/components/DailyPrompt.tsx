import { useEffect } from "react";
import type { Topic } from "../types";
import QuickAdd from "./QuickAdd";
import TapLog from "./TapLog";

export interface PromptTopic {
  topic: Topic;
  tint: string;
  doneToday: boolean;
}

interface Props {
  topics: PromptTopic[];
  onSaved: () => void;
  onClose: () => void;
}

/** "What went right today?" — opened once a day on Home while nothing is
 *  logged yet. Type a win (the quick-add bar) or tap an
 *  aspect; either saves straight away, with Undo, and the sheet stays open
 *  until Done / Not now. */
export default function DailyPrompt({ topics, onSaved, onClose }: Props) {
  const anyDone = topics.some((t) => t.doneToday);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onClose]);

  return (
    <div className="daily-prompt-backdrop" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div className="daily-prompt" role="dialog" aria-modal="true" aria-labelledby="daily-prompt-title">
        <h2 id="daily-prompt-title">What went right today?</h2>
        <p className="daily-prompt-hint">Even a small thing counts.</p>
        <QuickAdd topics={topics.map((t) => t.topic)} onSaved={onSaved} autoFocus placeholder="I…" />
        <p className="daily-prompt-or">or just tap one:</p>
        <div className="daily-prompt-taps">
          {topics.map(({ topic, tint, doneToday }) => (
            <TapLog key={topic.slug} topic={topic} doneToday={doneToday} tint={tint} onChanged={onSaved} named />
          ))}
        </div>
        <div className="daily-prompt-foot">
          <button type="button" className={anyDone ? "primary" : "tap-link"} onClick={onClose}>
            {anyDone ? "Done" : "Not now"}
          </button>
        </div>
      </div>
    </div>
  );
}
