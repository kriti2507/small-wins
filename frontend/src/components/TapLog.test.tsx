import { describe, it, expect } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import { MemoryRouter } from "react-router-dom";
import type { Topic } from "../types";
import { TapLogView } from "./TapLog";

const topic: Topic = { slug: "running", name: "Running", color: "green", layout: "photo-top", fields: [] };
const noop = () => {};

function view(props: Partial<Parameters<typeof TapLogView>[0]> = {}) {
  return renderToStaticMarkup(
    <MemoryRouter>
      <TapLogView
        topic={topic}
        doneToday={false}
        justLogged={null}
        busy={false}
        error=""
        tint="#4a7c3a"
        onTap={noop}
        onUndo={noop}
        {...props}
      />
    </MemoryRouter>,
  );
}

describe("TapLogView", () => {
  it("offers one tap when today has nothing", () => {
    const html = view();
    expect(html).toContain("✓ Did it today");
    expect(html).toContain('aria-label="Log Running for today"');
    expect(html).not.toContain("Done today");
  });

  it("shows done, without a button, once today has a win", () => {
    const html = view({ doneToday: true });
    expect(html).toContain("✓ Done today");
    expect(html).not.toContain("Did it today");
    expect(html).not.toContain("Undo");
  });

  it("right after a tap, offers Undo and a link to fill in details", () => {
    const html = view({ doneToday: true, justLogged: 7 });
    expect(html).toContain("Undo");
    expect(html).toContain('href="/topic/running/entry/7?edit=1"');
  });

  it("can't be tapped twice while saving", () => {
    expect(view({ busy: true })).toMatch(/disabled="">…<\/button>/);
  });

  it("can be labelled with the aspect's name instead", () => {
    expect(view({ named: true })).toMatch(/>Running<\/button>/);
    expect(view({ named: true, doneToday: true })).toContain("✓ Running");
    expect(view({ named: true, doneToday: true })).not.toContain("Done today");
  });

  it("shows an error", () => {
    expect(view({ error: "Could not reach the server." })).toContain("Could not reach the server.");
  });
});
