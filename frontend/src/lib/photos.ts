import type { Topic } from "../types";

// Whether a topic's entries take photos. A topic without them has the
// "text" layout: its forms skip the photo picker and its tiles are text only.

export function hasPhotos(topic: Pick<Topic, "layout">): boolean {
  return topic.layout !== "text";
}

/** The layout to save when the topic form's Photo tick is `on`: unticked is
 *  "text"; ticked keeps a photo layout the topic already has (or the
 *  default for a new one). */
export function layoutForPhotos(on: boolean, current?: string): string {
  if (!on) return "text";
  return current && current !== "text" ? current : "photo-top";
}
