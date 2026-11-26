import { describe, it, expect } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import { MemoryRouter } from "react-router-dom";
import type { Topic } from "../types";
import DailyPrompt from "./DailyPrompt";

const topic = (slug: string, name: string): Topic => ({ slug, name, color: "green", layout: "photo-top", fields: [] });
const noop = () => {};

function prompt(done: boolean[]) {
  const topics = [topic("running", "Running"), topic("reading", "Reading")].map((t, i) => ({
    topic: t,
    tint: "#4a7c3a",
    doneToday: done[i],
  }));
  return renderToStaticMarkup(
    <MemoryRouter>
      <DailyPrompt topics={topics} onSaved={noop} onClose={noop} />
    </MemoryRouter>,
  );
}

describe("DailyPrompt", () => {
  it("asks what went right, with a box to type in and a tap per aspect", () => {
    const html = prompt([false, false]);
    expect(html).toContain('role="dialog"');
    expect(html).toContain("What went right today?");
    expect(html).toContain('aria-label="Log a win"');
    expect(html).toContain('placeholder="I…"');
    expect(html).toMatch(/>Running<\/button>/);
    expect(html).toMatch(/>Reading<\/button>/);
    expect(html).toContain("Not now");
  });

  it("turns Not now into Done once something is logged", () => {
    const html = prompt([true, false]);
    expect(html).toContain("✓ Running");
    expect(html).toMatch(/class="primary"[^>]*>Done</);
    expect(html).not.toContain("Not now");
  });
});
