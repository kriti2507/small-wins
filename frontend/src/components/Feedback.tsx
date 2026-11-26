import { useEffect, useRef, useState } from "react";
import { useLocation } from "react-router-dom";
import { useAuth } from "../auth";
import { sendFeedback } from "../api/client";

// Matches MAX_FEEDBACK_CHARS in backend/app.py.
export const MAX_FEEDBACK = 2000;
// How long the thank-you stays before the panel closes itself.
const THANKS_MS = 2500;

interface PanelProps {
  text: string;
  onText: (text: string) => void;
  onSend: (e: React.FormEvent) => void;
  onCancel: () => void;
  busy: boolean;
  sent: boolean;
  error: string;
}

/** The open panel: a message box, or the thank-you once it's sent. */
export function FeedbackPanel({ text, onText, onSend, onCancel, busy, sent, error }: PanelProps) {
  if (sent) {
    return (
      <div className="feedback-panel" role="status">
        <p className="feedback-thanks">Thank you! I read every message.</p>
      </div>
    );
  }
  return (
    <form className="feedback-panel" onSubmit={onSend} aria-label="Send feedback">
      <label htmlFor="feedback-text">What's working, what isn't, what you wish it did?</label>
      <textarea
        id="feedback-text"
        rows={4}
        maxLength={MAX_FEEDBACK}
        value={text}
        onChange={(e) => onText(e.target.value)}
        autoFocus
      />
      {error && <p className="form-error">{error}</p>}
      <div className="toolbar">
        <button type="submit" className="primary" disabled={busy || !text.trim()}>
          {busy ? "Sending…" : "Send"}
        </button>
        <button type="button" onClick={onCancel} disabled={busy}>
          Cancel
        </button>
      </div>
    </form>
  );
}

/** A small Feedback pill in the bottom corner of every signed-in page. */
export default function Feedback() {
  const { user } = useAuth();
  const { pathname } = useLocation();
  const [open, setOpen] = useState(false);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [sent, setSent] = useState(false);
  const [error, setError] = useState("");
  const ref = useRef<HTMLDivElement>(null);

  // Close on Escape or a click outside, keeping whatever was typed.
  useEffect(() => {
    if (!open || busy) return;
    const onClick = (e: MouseEvent) => {
      if (!ref.current?.contains(e.target as Node)) setOpen(false);
    };
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    document.addEventListener("mousedown", onClick);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onClick);
      document.removeEventListener("keydown", onKey);
    };
  }, [open, busy]);

  useEffect(() => {
    if (!sent) return;
    const t = setTimeout(() => {
      setOpen(false);
      setSent(false);
    }, THANKS_MS);
    return () => clearTimeout(t);
  }, [sent]);

  if (!user || pathname === "/login") return null;

  async function send(e: React.FormEvent) {
    e.preventDefault();
    if (!text.trim() || busy) return;
    setBusy(true);
    setError("");
    try {
      await sendFeedback(text.trim(), pathname);
      setText("");
      setSent(true);
    } catch (err) {
      setError((err as Error).message || "Could not send that. Try again?");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="feedback" ref={ref}>
      {open && (
        <FeedbackPanel
          text={text}
          onText={setText}
          onSend={send}
          onCancel={() => setOpen(false)}
          busy={busy}
          sent={sent}
          error={error}
        />
      )}
      <button
        type="button"
        className="feedback-trigger"
        aria-expanded={open}
        onClick={() => {
          setError("");
          setOpen(!open);
        }}
      >
        Feedback
      </button>
    </div>
  );
}
