import { describe, expect, it } from "vitest";
import { extractVideoId, formatDuration, getThumbnailUrl } from "../utils/formatters";

describe("formatters", () => {
  it("formats durations into M:SS and H:MM:SS", () => {
    expect(formatDuration(0)).toBe("0:00");
    expect(formatDuration(null)).toBe("0:00");
    expect(formatDuration(65)).toBe("1:05");
    expect(formatDuration(3665)).toBe("1:01:05");
  });

  it("extracts 11-character YouTube video IDs", () => {
    expect(extractVideoId("https://www.youtube.com/watch?v=dQw4w9WgXcQ")).toBe("dQw4w9WgXcQ");
    expect(extractVideoId("https://youtu.be/dQw4w9WgXcQ")).toBe("dQw4w9WgXcQ");
    expect(extractVideoId("not-a-url")).toBe("");
    expect(extractVideoId(undefined)).toBe("");
  });

  it("builds thumbnail URLs", () => {
    expect(getThumbnailUrl("dQw4w9WgXcQ")).toBe(
      "https://img.youtube.com/vi/dQw4w9WgXcQ/hqdefault.jpg"
    );
  });
});
