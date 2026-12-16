import axios from "axios";

/**
 * A readable message for an API error. FastAPI sends `detail` as a string for HTTPException
 * and as a list of `{ loc, msg, type }` objects for 422 validation errors; rendering that list
 * directly shows "[object Object]" (or crashes React).
 */
export function getErrorMessage(err: unknown, fallback: string): string {
  const detail: unknown = axios.isAxiosError(err) ? err.response?.data?.detail : undefined;
  if (typeof detail === "string" && detail.trim()) return detail;
  if (Array.isArray(detail)) {
    const messages = detail
      .map((item) => (typeof item === "string" ? item : item?.msg))
      .filter((msg): msg is string => typeof msg === "string" && msg.trim() !== "");
    if (messages.length) return messages.join("; ");
  }
  return fallback;
}
