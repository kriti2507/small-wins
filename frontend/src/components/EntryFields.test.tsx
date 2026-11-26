import { describe, it, expect } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import type { Topic } from "../types";
import EntryFields from "./EntryFields";

const noop = () => {};
const topic = (layout: Topic["layout"]): Topic => ({
  slug: "journal",
  name: "Journal",
  color: "purple",
  layout,
  fields: [{ key: "title", label: "Title", type: "text", direction: "none" }],
});

function fields(t: Topic, extra: { preview?: string; existingImage?: string | null } = {}) {
  return renderToStaticMarkup(
    <EntryFields
      topic={t}
      values={{}}
      onChange={noop}
      preview={extra.preview ?? ""}
      onFile={noop}
      onClearFile={noop}
      existingImage={extra.existingImage}
      onRemoveExisting={noop}
    />,
  );
}

describe("EntryFields photo", () => {
  it("offers a photo where the aspect takes them", () => {
    expect(fields(topic("photo-top"))).toContain("Photo (optional)");
    expect(fields(topic("thumbnail"))).toContain('type="file"');
  });

  it("has no photo picker for a text-only aspect", () => {
    const html = fields(topic("text"));
    expect(html).not.toContain("Photo (optional)");
    expect(html).not.toContain('type="file"');
    expect(html).toContain("Title");
    expect(html).toContain('type="date"');
  });

  it("still shows a photo saved before photos were turned off, so it can be removed", () => {
    const html = fields(topic("text"), { existingImage: "/api/images/users/1/a.jpg" });
    expect(html).toContain('src="/api/images/users/1/a.jpg"');
    expect(html).toContain("Remove");
  });
});
