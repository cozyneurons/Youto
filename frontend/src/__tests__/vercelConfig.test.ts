import { describe, expect, it } from "vitest";
import vercelJson from "../../vercel.json?raw";

type HeaderRule = { source: string; headers: { key: string; value: string }[] };

const config = JSON.parse(vercelJson) as {
  headers: HeaderRule[];
};

const headers = Object.fromEntries(
  config.headers
    .filter((rule) => rule.source === "/(.*)")
    .flatMap((rule) => rule.headers)
    .map((h) => [h.key.toLowerCase(), h.value])
);

describe("vercel.json security headers", () => {
  it("sends the baseline security headers on every route", () => {
    expect(headers["x-content-type-options"]).toBe("nosniff");
    expect(headers["referrer-policy"]).toBe("strict-origin-when-cross-origin");
    expect(headers["x-frame-options"]).toBe("DENY");
    expect(headers["permissions-policy"]).toContain("camera=()");
  });

  it("sets no CSP or COOP, which would break Google sign-in and YouTube embeds", () => {
    expect(headers["content-security-policy"]).toBeUndefined();
    expect(headers["content-security-policy-report-only"]).toBeUndefined();
    expect(headers["cross-origin-opener-policy"]).toBeUndefined();
  });
});
