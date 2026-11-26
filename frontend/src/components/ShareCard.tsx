import { useEffect, useMemo, useRef, useState } from "react";
import type { CapsuleTopicData } from "./Capsule";
import { buttonColorFor } from "../lib/palette";
import { isoDate } from "../lib/dates";
import { cardFileName, cardModel, defaultOptions, type CardOptions } from "../lib/shareCard";
import { CARD_H, CARD_W, drawShareCard, loadCardFonts } from "../lib/drawShareCard";

interface Props {
  topicsData: CapsuleTopicData[];
  month: string; // "YYYY-MM"
  onClose: () => void;
}

function canvasBlob(canvas: HTMLCanvasElement): Promise<Blob> {
  return new Promise((resolve, reject) =>
    canvas.toBlob((b) => (b ? resolve(b) : reject(new Error("Could not make the picture."))), "image/png"),
  );
}

/** Pick what the month's card shows, preview it, then share or save it. */
export default function ShareCard({ topicsData, month, onClose }: Props) {
  const [opts, setOpts] = useState<CardOptions>(() => defaultOptions(topicsData));
  const [fontsReady, setFontsReady] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const model = useMemo(() => cardModel(topicsData, month, opts, isoDate(new Date())), [topicsData, month, opts]);
  const site = window.location.host;
  const nothingChosen = opts.slugs.length === 0;

  useEffect(() => {
    loadCardFonts().then(() => setFontsReady(true));
  }, []);

  useEffect(() => {
    const ctx = canvasRef.current?.getContext("2d");
    if (ctx) drawShareCard(ctx, model, opts.showNames, opts.showNumbers, site);
  }, [model, opts.showNames, opts.showNumbers, site, fontsReady]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && !busy && onClose();
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onClose, busy]);

  function toggle(slug: string) {
    setOpts((o) => ({
      ...o,
      // Keep Home's order whatever order they're ticked in.
      slugs: topicsData
        .map((d) => d.topic.slug)
        .filter((s) => (s === slug ? !o.slugs.includes(s) : o.slugs.includes(s))),
    }));
  }

  async function file(): Promise<File> {
    const blob = await canvasBlob(canvasRef.current!);
    return new File([blob], cardFileName(month), { type: "image/png" });
  }

  const canShareFiles =
    typeof navigator !== "undefined" &&
    typeof navigator.canShare === "function" &&
    navigator.canShare({ files: [new File([""], "x.png", { type: "image/png" })] });

  async function share() {
    setBusy(true);
    setError("");
    try {
      await navigator.share({ files: [await file()], title: `My ${model.title} in small wins` });
    } catch (err) {
      // Closing the share sheet isn't an error.
      if ((err as Error).name !== "AbortError") setError((err as Error).message || "Could not share.");
    } finally {
      setBusy(false);
    }
  }

  async function download() {
    setBusy(true);
    setError("");
    try {
      const f = await file();
      const url = URL.createObjectURL(f);
      const a = document.createElement("a");
      a.href = url;
      a.download = f.name;
      a.click();
      setTimeout(() => URL.revokeObjectURL(url), 10000);
    } catch (err) {
      setError((err as Error).message || "Could not save the picture.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="share-backdrop" onMouseDown={(e) => e.target === e.currentTarget && !busy && onClose()}>
      <div className="share-card" role="dialog" aria-modal="true" aria-labelledby="share-title">
        <div className="share-preview">
          <canvas ref={canvasRef} width={CARD_W} height={CARD_H} aria-label={`Preview of your ${model.title} card`} />
        </div>
        <div className="share-options">
          <h2 id="share-title">Share {model.title}</h2>
          <fieldset>
            <legend>Show these aspects</legend>
            {topicsData.map(({ topic, colorIndex }) => (
              <label key={topic.slug} className="share-check">
                <input type="checkbox" checked={opts.slugs.includes(topic.slug)} onChange={() => toggle(topic.slug)} />
                <span className="share-swatch" style={{ background: buttonColorFor(topic, colorIndex) }} />
                {topic.name}
              </label>
            ))}
          </fieldset>
          <fieldset>
            <legend>On the card</legend>
            <label className="share-check">
              <input
                type="checkbox"
                checked={opts.showNames}
                onChange={() => setOpts((o) => ({ ...o, showNames: !o.showNames }))}
              />
              Aspect names
            </label>
            <label className="share-check">
              <input
                type="checkbox"
                checked={opts.showNumbers}
                onChange={() => setOpts((o) => ({ ...o, showNumbers: !o.showNumbers }))}
              />
              Win and day counts
            </label>
          </fieldset>
          <p className="share-note">Only what's ticked is in the picture. Titles and notes never are.</p>
          {nothingChosen && <p className="form-error">Tick at least one aspect.</p>}
          {error && <p className="form-error">{error}</p>}
          <div className="toolbar">
            {canShareFiles && (
              <button type="button" className="primary" onClick={share} disabled={busy || nothingChosen}>
                Share…
              </button>
            )}
            <button
              type="button"
              className={canShareFiles ? "" : "primary"}
              onClick={download}
              disabled={busy || nothingChosen}
            >
              Save image
            </button>
            <button type="button" onClick={onClose} disabled={busy}>
              Close
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
