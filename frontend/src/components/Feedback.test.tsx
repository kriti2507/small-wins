import { describe, it, expect } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import { FeedbackPanel, MAX_FEEDBACK } from "./Feedback";

const noop = () => {};
function panel(props: Partial<Parameters<typeof FeedbackPanel>[0]> = {}) {
  return renderToStaticMarkup(
    <FeedbackPanel text="" onText={noop} onSend={noop} onCancel={noop} busy={false} sent={false} error="" {...props} />,
  );
}

describe("FeedbackPanel", () => {
  it("can't send an empty or blank message", () => {
    expect(panel()).toMatch(/<button type="submit" class="primary" disabled="">Send/);
    expect(panel({ text: "   " })).toMatch(/disabled="">Send/);
  });

  it("sends once something is written", () => {
    expect(panel({ text: "Love it" })).toMatch(/<button type="submit" class="primary">Send/);
  });

  it("caps the message at the server's limit", () => {
    expect(MAX_FEEDBACK).toBe(2000);
    expect(panel()).toContain(`maxLength="${MAX_FEEDBACK}"`);
  });

  it("shows sending and errors", () => {
    expect(panel({ text: "x", busy: true })).toContain("Sending…");
    expect(panel({ text: "x", error: "Could not reach the server." })).toContain("Could not reach the server.");
  });

  it("thanks the person once sent, without the form", () => {
    const html = panel({ sent: true });
    expect(html).toContain("Thank you!");
    expect(html).not.toContain("<textarea");
  });
});
