import axios, { AxiosError, type AxiosResponse, type InternalAxiosRequestConfig } from "axios";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import api from "../services/api";
import { ls } from "../utils/localStorage";
import { redirectToLogin } from "../utils/navigation";
import { useUIStore } from "../store/uiStore";

vi.mock("../utils/navigation", () => ({ redirectToLogin: vi.fn() }));

type Handler = (config: InternalAxiosRequestConfig) => AxiosResponse | number;

function response(config: InternalAxiosRequestConfig, status: number, data: unknown = {}) {
  return { data, status, statusText: "", headers: {}, config } as AxiosResponse;
}

function httpError(status: number, config = {} as InternalAxiosRequestConfig, data: unknown = {}) {
  return new AxiosError(`HTTP ${status}`, "ERR_BAD_RESPONSE", config, null, {
    ...response(config, status, data),
  });
}

/** Route every request of the api instance through `handler`; a number means that error status. */
function mockAdapter(handler: Handler) {
  const adapter = vi.fn(async (config: InternalAxiosRequestConfig) => {
    const result = handler(config);
    if (typeof result === "number") throw httpError(result, config);
    return result;
  });
  api.defaults.adapter = adapter;
  return adapter;
}

const authHeader = (config: InternalAxiosRequestConfig) =>
  String(config.headers?.Authorization ?? "");

describe("api 401 handling", () => {
  const originalAdapter = api.defaults.adapter;

  beforeEach(() => {
    localStorage.clear();
    vi.mocked(redirectToLogin).mockClear();
  });

  afterEach(() => {
    api.defaults.adapter = originalAdapter;
    vi.restoreAllMocks();
  });

  it("does not refresh or redirect when an auth endpoint returns 401", async () => {
    ls.setRefreshToken("stale-refresh");
    const post = vi.spyOn(axios, "post");
    mockAdapter(() => 401);

    await expect(api.post("/api/auth/google-oauth", { id_token: "bad" })).rejects.toMatchObject({
      response: { status: 401 },
    });

    expect(post).not.toHaveBeenCalled();
    expect(redirectToLogin).not.toHaveBeenCalled();
    expect(ls.getRefreshToken()).toBe("stale-refresh");
  });

  it("keeps the session when the refresh fails with a server error", async () => {
    ls.setToken("access-1");
    ls.setRefreshToken("refresh-1");
    vi.spyOn(axios, "post").mockRejectedValue(httpError(503));
    mockAdapter(() => 401);

    await expect(api.get("/api/courses/")).rejects.toMatchObject({ response: { status: 503 } });

    expect(redirectToLogin).not.toHaveBeenCalled();
    expect(ls.getToken()).toBe("access-1");
    expect(ls.getRefreshToken()).toBe("refresh-1");
  });

  it("uses tokens rotated by another tab instead of logging out", async () => {
    ls.setToken("access-1");
    ls.setRefreshToken("refresh-1");
    vi.spyOn(axios, "post").mockImplementation(async () => {
      // Another tab spent refresh-1 first and stored the new pair.
      ls.setToken("access-2");
      ls.setRefreshToken("refresh-2");
      throw httpError(401);
    });
    const adapter = mockAdapter((config) =>
      authHeader(config) === "Bearer access-2" ? response(config, 200, { ok: true }) : 401
    );

    const res = await api.get("/api/courses/");

    expect(res.data).toEqual({ ok: true });
    expect(adapter).toHaveBeenCalledTimes(2);
    expect(redirectToLogin).not.toHaveBeenCalled();
    expect(ls.getRefreshToken()).toBe("refresh-2");
  });

  it("ends the session when the refresh token is rejected", async () => {
    ls.setToken("access-1");
    ls.setRefreshToken("refresh-1");
    vi.spyOn(axios, "post").mockRejectedValue(httpError(401));
    mockAdapter(() => 401);

    await expect(api.get("/api/courses/")).rejects.toMatchObject({ response: { status: 401 } });

    expect(redirectToLogin).toHaveBeenCalledTimes(1);
  });

  it("shares one refresh between concurrent 401s", async () => {
    ls.setToken("access-1");
    ls.setRefreshToken("refresh-1");
    const post = vi.spyOn(axios, "post").mockImplementation(async () => {
      await new Promise((r) => setTimeout(r, 10));
      return { data: { access_token: "access-2", refresh_token: "refresh-2" } };
    });
    mockAdapter((config) =>
      authHeader(config) === "Bearer access-2" ? response(config, 200, config.url) : 401
    );

    const [a, b] = await Promise.all([api.get("/api/courses/"), api.get("/api/notifications/")]);

    expect(post).toHaveBeenCalledTimes(1);
    expect(a.data).toBe("/api/courses/");
    expect(b.data).toBe("/api/notifications/");
    expect(ls.getToken()).toBe("access-2");
    expect(redirectToLogin).not.toHaveBeenCalled();
  });

  it("retries a request without a bearer header at most once", async () => {
    // FastAPI >= 0.133 answers a missing bearer header with 401; that must not loop.
    ls.setRefreshToken("refresh-1");
    vi.spyOn(axios, "post").mockResolvedValue({
      data: { access_token: "access-2", refresh_token: "refresh-2" },
    });
    const adapter = mockAdapter(() => 401);

    await expect(api.get("/api/courses/")).rejects.toMatchObject({ response: { status: 401 } });

    expect(adapter).toHaveBeenCalledTimes(2);
    expect(redirectToLogin).not.toHaveBeenCalled();
  });

  it("does not redirect a signed-out visitor when a request without a token gets 401", async () => {
    // e.g. a notifications poll that raced a sign-out while the user heads to /signup.
    mockAdapter(() => 401);

    await expect(api.get("/api/notifications/")).rejects.toMatchObject({
      response: { status: 401 },
    });

    expect(redirectToLogin).not.toHaveBeenCalled();
  });

  it("redirects to login when a signed-in request gets 401 and there is no refresh token", async () => {
    ls.setToken("access-1");
    mockAdapter(() => 401);

    await expect(api.get("/api/courses/")).rejects.toMatchObject({ response: { status: 401 } });

    expect(redirectToLogin).toHaveBeenCalledTimes(1);
  });

  it.each([
    "/api/auth/login",
    "/api/auth/signup",
    "/api/auth/verify-email",
    "/api/auth/resend-verification",
    "/api/auth/forgot-password",
    "/api/auth/reset-password",
    "/api/auth/guest",
  ])("never refreshes when %s answers 401", async (url) => {
    ls.setToken("access-1");
    ls.setRefreshToken("refresh-1");
    const post = vi.spyOn(axios, "post");
    mockAdapter(() => 401);

    await expect(api.post(url, {})).rejects.toMatchObject({ response: { status: 401 } });

    expect(post).not.toHaveBeenCalled();
    expect(redirectToLogin).not.toHaveBeenCalled();
    expect(ls.getRefreshToken()).toBe("refresh-1");
  });
});

describe("api guest_limit handling", () => {
  const originalAdapter = api.defaults.adapter;

  beforeEach(() => {
    localStorage.clear();
    vi.mocked(redirectToLogin).mockClear();
    useUIStore.setState({ signupPrompt: null });
  });

  afterEach(() => {
    api.defaults.adapter = originalAdapter;
    vi.restoreAllMocks();
  });

  const guestLimit = {
    detail: {
      code: "guest_limit",
      feature: "summary",
      message: "You've used your free demo summary.",
    },
  };

  it("opens the sign-up prompt, rejects, and does not refresh", async () => {
    ls.setToken("access-1");
    ls.setRefreshToken("refresh-1");
    const post = vi.spyOn(axios, "post");
    api.defaults.adapter = vi.fn(async (config: InternalAxiosRequestConfig) => {
      throw httpError(403, config, guestLimit);
    });

    await expect(api.post("/api/lessons/3/generate-summary")).rejects.toMatchObject({
      response: { status: 403 },
    });

    expect(useUIStore.getState().signupPrompt).toEqual({ feature: "summary" });
    expect(post).not.toHaveBeenCalled();
    expect(redirectToLogin).not.toHaveBeenCalled();
    expect(ls.getToken()).toBe("access-1");
  });

  it("leaves the prompt closed for other 403s", async () => {
    api.defaults.adapter = vi.fn(async (config: InternalAxiosRequestConfig) => {
      throw httpError(403, config, { detail: "Not your course" });
    });

    await expect(api.get("/api/courses/9")).rejects.toMatchObject({ response: { status: 403 } });

    expect(useUIStore.getState().signupPrompt).toBeNull();
  });
});
