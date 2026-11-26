import { describe, it, expect } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import { MemoryRouter } from "react-router-dom";
import type { Topic } from "../types";
import EntryList from "./EntryList";

const topic = (layout: Topic["layout"]): Topic => ({
  slug: "journal",
  name: "Journal",
  color: "purple",
  layout,
  fields: [{ key: "title", label: "Title", type: "text", direction: "none" }],
});
const entries = [{ id: 1, date: "2026-11-26", title: "A good talk", image: "/api/images/users/1/a.jpg" }];

function list(t: Topic) {
  return renderToStaticMarkup(
    <MemoryRouter>
      <EntryList topic={t} entries={entries} colorIndex={0} onDeleted={() => {}} />
    </MemoryRouter>,
  );
}

describe("EntryList layouts", () => {
  it("shows the photo block in the photo layouts", () => {
    expect(list(topic("photo-top"))).toContain('class="tile photo-top"');
    expect(list(topic("photo-top"))).toContain('class="photo"');
    expect(list(topic("thumbnail"))).toContain('class="photo"');
  });

  it("is text only for an aspect without photos", () => {
    const html = list(topic("text"));
    expect(html).toContain('class="tile text"');
    expect(html).not.toContain('class="photo"');
    expect(html).not.toContain("<img");
    expect(html).toContain("A good talk");
  });
});
