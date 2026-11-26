import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import type { Topic } from "../types";
import { addEntry, deleteEntry } from "../api/client";
import { isoDate } from "../lib/dates";
import { tapPayload } from "../lib/tapLog";

// How long Undo stays after a tap (matches the quick-add bar).
const UNDO_MS = 10000;

interface ViewProps {
  topic: Topic;
  doneToday: boolean;
  justLogged: number | null; // id of the entry this tap made, while Undo shows
  busy: boolean;
  error: string;
  tint: string;
  onTap: () => void;
  onUndo: () => void;
  named?: boolean; // label with the aspect's name (the daily prompt's chips)
}

/** The tile's one-tap control: a "Did it today" button, or, once today has
 *  a win, a quiet "Done today" (with Undo and Add details right after a tap). */
export function TapLogView({ topic, doneToday, justLogged, busy, error, tint, onTap, onUndo, named }: ViewProps) {
  const doneLabel = named ? `✓ ${topic.name}` : "✓ Done today";
  const tapLabel = named ? topic.name : "✓ Did it today";
  if (justLogged != null) {
    return (
      <div className="tap-log">
        <p className="tap-done" role="status" style={{ color: tint }}>
          {doneLabel}
        </p>
        <p className="tap-after">
          <button type="button" className="tap-link" onClick={onUndo} disabled={busy}>
            Undo
          </button>
          {" · "}
          <Link to={`/topic/${topic.slug}/entry/${justLogged}?edit=1`}>Add details</Link>
        </p>
        {error && <p className="form-error">{error}</p>}
      </div>
    );
  }
  if (doneToday) {
    return (
      <div className="tap-log">
        <p className="tap-done" style={{ color: tint }}>
          {doneLabel}
        </p>
      </div>
    );
  }
  return (
    <div className="tap-log">
      <button
        type="button"
        className="tap-button"
        style={{ borderColor: tint, color: tint }}
        aria-label={`Log ${topic.name} for today`}
        onClick={onTap}
        disabled={busy}
      >
        {busy ? "…" : tapLabel}
      </button>
      {error && <p className="form-error">{error}</p>}
    </div>
  );
}

interface Props {
  topic: Topic;
  doneToday: boolean;
  tint: string;
  onChanged: () => void;
  named?: boolean;
}

/** One tap logs a blank win for today on this aspect; Undo deletes it. */
export default function TapLog({ topic, doneToday, tint, onChanged, named }: Props) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [justLogged, setJustLogged] = useState<number | null>(null);

  useEffect(() => {
    if (justLogged == null) return;
    const t = setTimeout(() => setJustLogged(null), UNDO_MS);
    return () => clearTimeout(t);
  }, [justLogged]);

  async function tap() {
    if (busy) return;
    setBusy(true);
    setError("");
    try {
      const entry = await addEntry(topic.slug, tapPayload(isoDate(new Date())), "tap");
      setJustLogged(entry.id);
      onChanged();
    } catch (err) {
      setError((err as Error).message || "Could not log that.");
    } finally {
      setBusy(false);
    }
  }

  async function undo() {
    if (justLogged == null || busy) return;
    setBusy(true);
    setError("");
    try {
      await deleteEntry(topic.slug, justLogged);
      setJustLogged(null);
      onChanged();
    } catch (err) {
      setError((err as Error).message || "Could not undo.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <TapLogView
      topic={topic}
      doneToday={doneToday}
      justLogged={justLogged}
      busy={busy}
      error={error}
      tint={tint}
      onTap={tap}
      onUndo={undo}
      named={named}
    />
  );
}
