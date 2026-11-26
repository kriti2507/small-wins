import type { CardModel } from "./shareCard";
import { fitBoxes } from "./shareCard";
import { WEEKDAYS } from "./dates";

// Draws a CardModel as a 1080×1350 (4:5) picture: fits an Instagram post and
// reads well on X, LinkedIn or in a message. Colours mirror style.css.

export const CARD_W = 1080;
export const CARD_H = 1350;

const PAPER = "#faf5ec";
const CARD = "#fffdf8";
const BORDER = "#e7dcc9";
const OUTSIDE = "#f1e8d9";
const INK = "#3d3229";
const MUTED = "#8a7a63";
const FAINT = "#b3a58e";
const ACCENT = "#b3654a";

const DISPLAY = '"Fraunces", Georgia, serif';
const BODY = '"Lora", Georgia, serif';
const HAND = '"Caveat", cursive';

const PAD = 80;
const GAP = 12;
const BOX = 24;
const BOX_GAP = 6;

function roundRect(ctx: CanvasRenderingContext2D, x: number, y: number, w: number, h: number, r: number) {
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.arcTo(x + w, y, x + w, y + h, r);
  ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r);
  ctx.arcTo(x, y, x + w, y, r);
  ctx.closePath();
}

/** Wait (briefly) for the app's fonts so the picture isn't drawn in Georgia. */
export async function loadCardFonts(): Promise<void> {
  if (typeof document === "undefined" || !document.fonts) return;
  const wanted = [`600 76px ${DISPLAY}`, `400 24px ${BODY}`, `italic 400 22px ${BODY}`, `600 44px ${HAND}`];
  const timeout = new Promise((resolve) => setTimeout(resolve, 1500));
  await Promise.race([Promise.all(wanted.map((f) => document.fonts.load(f).catch(() => []))), timeout]);
}

export function drawShareCard(ctx: CanvasRenderingContext2D, model: CardModel, showNames: boolean, showNumbers: boolean, site: string) {
  const inner = CARD_W - PAD * 2;
  ctx.clearRect(0, 0, CARD_W, CARD_H);
  ctx.fillStyle = PAPER;
  ctx.fillRect(0, 0, CARD_W, CARD_H);
  ctx.textBaseline = "alphabetic";

  // Header: brand, month, how it went.
  ctx.fillStyle = ACCENT;
  ctx.font = `600 24px ${BODY}`;
  ctx.fillText("SMALL WINS", PAD, 112);
  ctx.fillStyle = INK;
  ctx.font = `600 76px ${DISPLAY}`;
  ctx.fillText(model.title, PAD, 196);
  ctx.fillStyle = MUTED;
  ctx.font = `600 46px ${HAND}`;
  ctx.fillText(model.subtitle, PAD, 256);

  // Legend: wraps onto as many rows as it needs; measured first so the grid
  // can take whatever height is left.
  const showLegend = model.aspects.length > 0 && (showNames || showNumbers);
  ctx.font = `400 26px ${BODY}`;
  const items = model.aspects.map((a) => {
    const label = [showNames ? a.name : "", showNumbers ? String(a.count) : ""].filter(Boolean).join("  ");
    return { a, label, w: 28 + 12 + ctx.measureText(label).width };
  });
  const rows: (typeof items)[] = [];
  if (showLegend) {
    let row: typeof items = [];
    let used = 0;
    for (const it of items) {
      if (row.length && used + it.w > inner) {
        rows.push(row);
        row = [];
        used = 0;
      }
      row.push(it);
      used += it.w + 36;
    }
    if (row.length) rows.push(row);
  }
  const shownRows = rows.slice(0, 3);
  const legendH = shownRows.length ? shownRows.length * 46 + 24 : 0;
  const footerY = CARD_H - 64;
  const legendTop = footerY - 54 - legendH;

  // Calendar grid.
  const headY = 318;
  ctx.fillStyle = FAINT;
  ctx.font = `italic 400 22px ${BODY}`;
  ctx.textAlign = "center";
  const cw = (inner - GAP * 6) / 7;
  WEEKDAYS.forEach((d, i) => ctx.fillText(d, PAD + i * (cw + GAP) + cw / 2, headY));
  ctx.textAlign = "left";

  const gridTop = headY + 24;
  const weeks = model.weeks.length;
  const ch = Math.min(128, (legendTop - 24 - gridTop - GAP * (weeks - 1)) / weeks);
  const perRow = Math.max(1, Math.floor((cw - 24 + BOX_GAP) / (BOX + BOX_GAP)));
  const boxRows = Math.max(1, Math.floor((ch - 46 - 10 + BOX_GAP) / (BOX + BOX_GAP)));

  model.weeks.forEach((week, wi) => {
    week.forEach((day, di) => {
      const x = PAD + di * (cw + GAP);
      const y = gridTop + wi * (ch + GAP);
      roundRect(ctx, x, y, cw, ch, 12);
      if (!day.inMonth) {
        ctx.fillStyle = OUTSIDE;
        ctx.fill();
        return;
      }
      ctx.fillStyle = CARD;
      ctx.fill();
      ctx.strokeStyle = BORDER;
      ctx.lineWidth = 2;
      if (day.future) ctx.setLineDash([6, 6]);
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.fillStyle = day.future ? FAINT : MUTED;
      ctx.font = `400 22px ${BODY}`;
      ctx.fillText(String(day.day), x + 12, y + 32);

      const { shown, more } = fitBoxes(day.boxes, perRow * boxRows);
      shown.forEach((color, i) => {
        const bx = x + 12 + (i % perRow) * (BOX + BOX_GAP);
        const by = y + 46 + Math.floor(i / perRow) * (BOX + BOX_GAP);
        roundRect(ctx, bx, by, BOX, BOX, 5);
        ctx.fillStyle = color;
        ctx.fill();
      });
      if (more) {
        const i = shown.length;
        const bx = x + 12 + (i % perRow) * (BOX + BOX_GAP);
        const by = y + 46 + Math.floor(i / perRow) * (BOX + BOX_GAP);
        ctx.fillStyle = MUTED;
        ctx.font = `600 17px ${BODY}`;
        ctx.fillText(`+${more}`, bx, by + 18);
      }
    });
  });

  // Legend rows.
  shownRows.forEach((row, ri) => {
    let x = PAD;
    const y = legendTop + 24 + ri * 46;
    row.forEach(({ a, label, w }) => {
      roundRect(ctx, x, y, 28, 28, 7);
      ctx.fillStyle = a.color;
      ctx.fill();
      ctx.fillStyle = INK;
      ctx.font = `400 26px ${BODY}`;
      ctx.fillText(label, x + 40, y + 23);
      x += w + 36;
    });
  });

  // Footer: where it's from.
  ctx.strokeStyle = BORDER;
  ctx.lineWidth = 2;
  ctx.setLineDash([4, 6]);
  ctx.beginPath();
  ctx.moveTo(PAD, footerY - 36);
  ctx.lineTo(CARD_W - PAD, footerY - 36);
  ctx.stroke();
  ctx.setLineDash([]);
  ctx.fillStyle = MUTED;
  ctx.font = `600 34px ${HAND}`;
  ctx.fillText("tracked with Small Wins", PAD, footerY);
  ctx.textAlign = "right";
  ctx.font = `400 22px ${BODY}`;
  ctx.fillStyle = FAINT;
  ctx.fillText(site, CARD_W - PAD, footerY);
  ctx.textAlign = "left";
}
