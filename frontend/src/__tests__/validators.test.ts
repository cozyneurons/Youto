import { describe, expect, it } from "vitest";
import { isStrongPassword, isValidEmail, isValidYouTubeUrl } from "../utils/validators";

describe("validators", () => {
  it("validates supported YouTube playlist and video URLs", () => {
    expect(isValidYouTubeUrl("https://www.youtube.com/playlist?list=PL123456")).toBe(true);
    expect(isValidYouTubeUrl("https://www.youtube.com/watch?v=dQw4w9WgXcQ&list=PL123")).toBe(true);
    expect(isValidYouTubeUrl("https://youtu.be/dQw4w9WgXcQ")).toBe(true);
    expect(isValidYouTubeUrl("https://example.com/playlist?list=PL123")).toBe(false);
  });

  it("validates email addresses", () => {
    expect(isValidEmail("user@youto.app")).toBe(true);
    expect(isValidEmail("invalid-email")).toBe(false);
    expect(isValidEmail("user@domain")).toBe(false);
  });

  it("checks password minimum length", () => {
    expect(isStrongPassword("12345678")).toBe(true);
    expect(isStrongPassword("short")).toBe(false);
  });
});
