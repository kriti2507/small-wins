import { describe, it, expect } from "vitest";
import { hasPhotos, layoutForPhotos } from "./photos";

describe("hasPhotos", () => {
  it("is on for the photo layouts and off for text", () => {
    expect(hasPhotos({ layout: "photo-top" })).toBe(true);
    expect(hasPhotos({ layout: "thumbnail" })).toBe(true);
    expect(hasPhotos({ layout: "text" })).toBe(false);
  });
});

describe("layoutForPhotos", () => {
  it("unticked is text", () => {
    expect(layoutForPhotos(false)).toBe("text");
    expect(layoutForPhotos(false, "thumbnail")).toBe("text");
  });
  it("ticked keeps the photo layout already chosen", () => {
    expect(layoutForPhotos(true, "thumbnail")).toBe("thumbnail");
    expect(layoutForPhotos(true, "photo-top")).toBe("photo-top");
  });
  it("ticked on a new or text topic is the default photo layout", () => {
    expect(layoutForPhotos(true)).toBe("photo-top");
    expect(layoutForPhotos(true, "text")).toBe("photo-top");
  });
});
