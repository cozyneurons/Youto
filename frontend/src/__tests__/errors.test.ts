import { AxiosError, type AxiosResponse } from "axios";
import { describe, expect, it } from "vitest";
import { getErrorMessage } from "../utils/errors";

const apiError = (data: unknown) =>
  new AxiosError("Request failed", "ERR_BAD_REQUEST", undefined, null, {
    status: 422,
    data,
  } as AxiosResponse);

describe("getErrorMessage", () => {
  it("returns a string detail as is", () => {
    expect(getErrorMessage(apiError({ detail: "Email already registered" }), "x")).toBe(
      "Email already registered"
    );
  });

  it("joins FastAPI validation errors into readable text", () => {
    const err = apiError({
      detail: [
        { loc: ["body", "password"], msg: "String should have at least 8 characters", type: "x" },
        { loc: ["body", "email"], msg: "value is not a valid email address", type: "y" },
      ],
    });

    expect(getErrorMessage(err, "fallback")).toBe(
      "String should have at least 8 characters; value is not a valid email address"
    );
  });

  it("falls back for missing, empty or unknown details and non-API errors", () => {
    expect(getErrorMessage(apiError({}), "fallback")).toBe("fallback");
    expect(getErrorMessage(apiError({ detail: [] }), "fallback")).toBe("fallback");
    expect(getErrorMessage(apiError({ detail: { code: 1 } }), "fallback")).toBe("fallback");
    expect(getErrorMessage(new Error("boom"), "fallback")).toBe("fallback");
    expect(getErrorMessage(undefined, "fallback")).toBe("fallback");
  });
});
