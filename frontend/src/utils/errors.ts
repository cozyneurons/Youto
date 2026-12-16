import axios from "axios";

function errorDetail(err: unknown): unknown {
  return axios.isAxiosError(err) ? err.response?.data?.detail : undefined;
}

/**
 * A readable message for an API error. FastAPI sends `detail` as a string for HTTPException,
 * as a list of `{ loc, msg, type }` objects for 422 validation errors, and our structured
 * errors as `{ code, message }`; rendering a list or object directly shows "[object Object]"
 * (or crashes React).
 */
export function getErrorMessage(err: unknown, fallback: string): string {
  const detail = errorDetail(err);
  if (typeof detail === "string" && detail.trim()) return detail;
  if (Array.isArray(detail)) {
    const messages = detail
      .map((item) => (typeof item === "string" ? item : item?.msg))
      .filter((msg): msg is string => typeof msg === "string" && msg.trim() !== "");
    if (messages.length) return messages.join("; ");
  }
  if (detail && typeof detail === "object" && "message" in detail) {
    const { message } = detail as { message: unknown };
    if (typeof message === "string" && message.trim()) return message;
  }
  return fallback;
}

/** The `code` of a structured `{ code, message }` error, e.g. "email_not_verified". */
export function getErrorCode(err: unknown): string | undefined {
  const detail = errorDetail(err);
  if (detail && typeof detail === "object" && !Array.isArray(detail) && "code" in detail) {
    const { code } = detail as { code: unknown };
    if (typeof code === "string") return code;
  }
  return undefined;
}
