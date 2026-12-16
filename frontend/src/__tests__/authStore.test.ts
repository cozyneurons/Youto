import { AxiosError, type AxiosResponse } from "axios";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { authService } from "../services/authService";
import { LOGOUT_REVOKE_TIMEOUT_MS, useAuthStore } from "../store/authStore";
import { ls } from "../utils/localStorage";

describe("useAuthStore", () => {
  const sampleUser = {
    id: 1,
    email: "learner@youto.app",
    name: "Learner",
    avatar_url: null,
    created_at: null,
  };

  beforeEach(() => {
    localStorage.clear();
    useAuthStore.setState({
      user: null,
      token: null,
      isAuthenticated: false,
      isLoading: false,
      error: null,
    });
    vi.restoreAllMocks();
  });

  it("hydrates user and token from localStorage", () => {
    ls.setToken("tok-123");
    ls.setUser(sampleUser);

    useAuthStore.getState().hydrate();

    const state = useAuthStore.getState();
    expect(state.isAuthenticated).toBe(true);
    expect(state.token).toBe("tok-123");
    expect(state.user?.email).toBe("learner@youto.app");
  });

  it("logs in and persists tokens", async () => {
    vi.spyOn(authService, "login").mockResolvedValue({
      access_token: "access-abc",
      refresh_token: "refresh-xyz",
      token_type: "bearer",
      user: sampleUser,
    });

    await useAuthStore.getState().login("learner@youto.app", "password123");

    const state = useAuthStore.getState();
    expect(state.isAuthenticated).toBe(true);
    expect(ls.getToken()).toBe("access-abc");
    expect(ls.getRefreshToken()).toBe("refresh-xyz");
  });

  it("does not sign in after signup: the email link does that", async () => {
    const signup = vi
      .spyOn(authService, "signup")
      .mockResolvedValue({ message: "Check your email to verify your account." });

    await useAuthStore.getState().signup("learner@youto.app", "password123", "Learner");

    expect(signup).toHaveBeenCalledWith("learner@youto.app", "password123", "Learner");
    expect(useAuthStore.getState().isAuthenticated).toBe(false);
    expect(ls.getToken()).toBeNull();
  });

  it.each([
    ["startDemo", "startGuest", () => useAuthStore.getState().startDemo()],
    ["verifyEmail", "verifyEmail", () => useAuthStore.getState().verifyEmail("tok")],
    ["resetPassword", "resetPassword", () => useAuthStore.getState().resetPassword("tok", "pw")],
  ] as const)("%s persists the session like login", async (_name, method, action) => {
    const user = { ...sampleUser, is_guest: method === "startGuest" };
    vi.spyOn(authService, method).mockResolvedValue({
      access_token: "access-abc",
      refresh_token: "refresh-xyz",
      token_type: "bearer",
      user,
    });

    await action();

    const state = useAuthStore.getState();
    expect(state.isAuthenticated).toBe(true);
    expect(state.user?.is_guest).toBe(method === "startGuest");
    expect(ls.getToken()).toBe("access-abc");
    expect(ls.getRefreshToken()).toBe("refresh-xyz");
    expect(ls.getUser()?.is_guest).toBe(method === "startGuest");
  });

  it("keeps the visitor signed out when the demo is full", async () => {
    vi.spyOn(authService, "startGuest").mockRejectedValue(
      new AxiosError("Too Many Requests", "ERR_BAD_REQUEST", undefined, null, {
        status: 429,
        data: { detail: { code: "guest_cap", message: "The demo is busy today." } },
      } as AxiosResponse)
    );

    await expect(useAuthStore.getState().startDemo()).rejects.toBeTruthy();

    expect(useAuthStore.getState().isAuthenticated).toBe(false);
    expect(useAuthStore.getState().isLoading).toBe(false);
    expect(ls.getToken()).toBeNull();
  });

  it("stores FastAPI validation errors as readable text", async () => {
    vi.spyOn(authService, "signup").mockRejectedValue(
      new AxiosError("Unprocessable", "ERR_BAD_REQUEST", undefined, null, {
        status: 422,
        data: { detail: [{ loc: ["body", "email"], msg: "value is not a valid email" }] },
      } as AxiosResponse)
    );

    await expect(useAuthStore.getState().signup("bad", "password123")).rejects.toBeTruthy();

    expect(useAuthStore.getState().error).toBe("value is not a valid email");
  });

  it("clears state and localStorage on logout", async () => {
    const logoutSpy = vi.spyOn(authService, "logout").mockResolvedValue(undefined as never);
    ls.setToken("access-abc");
    ls.setRefreshToken("refresh-xyz");
    ls.setUser(sampleUser);
    useAuthStore.setState({ user: sampleUser, token: "access-abc", isAuthenticated: true });

    await useAuthStore.getState().logout();

    const state = useAuthStore.getState();
    expect(state.isAuthenticated).toBe(false);
    expect(state.user).toBeNull();
    expect(ls.getToken()).toBeNull();
    expect(ls.getRefreshToken()).toBeNull();
    // The refresh token is sent for server-side revocation before storage is cleared.
    expect(logoutSpy).toHaveBeenCalledWith("refresh-xyz");
  });

  describe("logout revocation", () => {
    afterEach(() => {
      vi.useRealTimers();
    });

    it("clears storage at once and waits for the revocation request", async () => {
      vi.useFakeTimers();
      let finish: () => void = () => {};
      vi.spyOn(authService, "logout").mockReturnValue(
        new Promise<void>((resolve) => {
          finish = resolve;
        })
      );
      ls.setToken("access-abc");
      ls.setRefreshToken("refresh-xyz");

      let settled = false;
      const done = useAuthStore
        .getState()
        .logout()
        .then(() => {
          settled = true;
        });

      expect(ls.getToken()).toBeNull();
      expect(ls.getRefreshToken()).toBeNull();
      await vi.advanceTimersByTimeAsync(500);
      expect(settled).toBe(false);

      finish();
      await done;
      expect(settled).toBe(true);
    });

    it("stops waiting after the timeout when the server is slow", async () => {
      vi.useFakeTimers();
      vi.spyOn(authService, "logout").mockReturnValue(new Promise<void>(() => {}));
      ls.setRefreshToken("refresh-xyz");

      let settled = false;
      void useAuthStore
        .getState()
        .logout()
        .then(() => {
          settled = true;
        });

      await vi.advanceTimersByTimeAsync(LOGOUT_REVOKE_TIMEOUT_MS - 1);
      expect(settled).toBe(false);
      await vi.advanceTimersByTimeAsync(1);
      expect(settled).toBe(true);
    });
  });
});
