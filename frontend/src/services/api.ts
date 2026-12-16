import axios, { type AxiosError, type InternalAxiosRequestConfig } from "axios";
import { API_BASE_URL } from "../utils/constants";
import { ls } from "../utils/localStorage";
import { redirectToLogin } from "../utils/navigation";
import { useUIStore } from "../store/uiStore";

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: { "Content-Type": "application/json" },
});

// Attach JWT to every request
api.interceptors.request.use((config) => {
  const token = ls.getToken();
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// Detect HTML responses: this happens when VITE_API_URL is wrong/unset
// and Vercel returns index.html instead of JSON.
api.interceptors.response.use(
  (res) => {
    const contentType = String(res.headers["content-type"] ?? "");
    if (contentType.includes("text/html")) {
      return Promise.reject(
        new Error("Backend not reachable: received HTML instead of JSON. Check VITE_API_URL.")
      );
    }
    return res;
  },
  (err) => Promise.reject(err)
); // MUST reject, otherwise Axios treats it as success

// Auth endpoints answer 401/403 for bad credentials, an unverified email or a bad token. That
// is an error for the caller to show, never a reason to refresh (FE-3).
const AUTH_ENDPOINT =
  /\/api\/auth\/(login|signup|google-oauth|refresh|logout|verify-email|resend-verification|forgot-password|reset-password|guest)(\/|\?|$)/;

/** A demo account used up a feature: ask the visitor to sign up. The caller still gets the error. */
function openSignupPromptOnGuestLimit(err: AxiosError) {
  const detail = (err.response?.data as { detail?: unknown } | undefined)?.detail;
  if (err.response?.status !== 403 || !detail || typeof detail !== "object") return;
  const { code, feature } = detail as { code?: unknown; feature?: unknown };
  if (code === "guest_limit") {
    useUIStore.getState().openSignupPrompt(typeof feature === "string" ? feature : undefined);
  }
}

type RetriableRequest = InternalAxiosRequestConfig & { _retry?: boolean };
type Waiter = { resolve: (token: string) => void; reject: (err: unknown) => void };

// One refresh at a time per tab; concurrent 401s wait for it and share the result.
let refreshing = false;
let queue: Waiter[] = [];

const flush = (err: unknown, token?: string) => {
  queue.forEach((w) => (err ? w.reject(err) : w.resolve(token as string)));
  queue = [];
};

const retryWith = (req: RetriableRequest, token: string) => {
  req.headers.Authorization = `Bearer ${token}`;
  return api(req);
};

// On 401, refresh the access token once and retry the request.
api.interceptors.response.use(
  (res) => res,
  async (err: AxiosError) => {
    openSignupPromptOnGuestLimit(err);
    const req = err.config as RetriableRequest | undefined;
    // Each request is retried at most once, so a 401 that survives a refresh (for example a
    // missing bearer header, which FastAPI >= 0.133 answers with 401) can't loop.
    if (err.response?.status !== 401 || !req || req._retry || AUTH_ENDPOINT.test(req.url ?? "")) {
      return Promise.reject(err);
    }
    req._retry = true;

    // Another request or tab already rotated the tokens: the one we sent is stale, just retry.
    const current = ls.getToken();
    if (current && req.headers?.Authorization !== `Bearer ${current}`) {
      return retryWith(req, current);
    }

    if (refreshing) {
      return new Promise<string>((resolve, reject) => queue.push({ resolve, reject })).then(
        (token) => retryWith(req, token)
      );
    }

    const sent = ls.getRefreshToken();
    if (!sent) {
      // Only a signed-in request (it carried a token) means the session ended. A request sent
      // without one, e.g. a poll that raced a sign-out, must not yank a signed-out visitor
      // off a public page such as /signup.
      if (req.headers?.Authorization) redirectToLogin();
      return Promise.reject(err);
    }

    refreshing = true;
    try {
      // Bare axios: the refresh call must not go through these interceptors.
      const { data } = await axios.post(`${API_BASE_URL}/api/auth/refresh`, {
        refresh_token: sent,
      });
      ls.setToken(data.access_token);
      ls.setRefreshToken(data.refresh_token);
      flush(null, data.access_token);
      return retryWith(req, data.access_token);
    } catch (refreshErr) {
      const status = axios.isAxiosError(refreshErr) ? refreshErr.response?.status : undefined;
      const rejected = status === 401 || status === 403;
      const latest = ls.getRefreshToken();
      const latestAccess = ls.getToken();
      if (rejected && latest && latest !== sent && latestAccess) {
        // FE-4: another tab used the same refresh token first and stored the new pair.
        flush(null, latestAccess);
        return retryWith(req, latestAccess);
      }
      flush(refreshErr);
      // Only a real rejection ends the session. Network errors and 5xx keep the tokens (FE-4).
      if (rejected) redirectToLogin();
      return Promise.reject(refreshErr);
    } finally {
      refreshing = false;
    }
  }
);

export default api;
