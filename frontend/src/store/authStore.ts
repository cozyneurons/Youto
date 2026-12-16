import { create } from "zustand";
import type { AuthTokens, User } from "../types";
import { authService } from "../services/authService";
import { ls } from "../utils/localStorage";
import { getErrorMessage } from "../utils/errors";

interface AuthState {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  error: string | null;

  login: (email: string, password: string) => Promise<void>;
  /** Registers an unverified account; nobody is signed in until the email link is opened. */
  signup: (email: string, password: string, name?: string) => Promise<void>;
  loginWithGoogle: (idToken: string) => Promise<void>;
  /** Signs in as a fresh demo (guest) account. */
  startDemo: () => Promise<void>;
  /** Confirms the email link and signs the user in. */
  verifyEmail: (token: string) => Promise<void>;
  /** Sets a new password from the email link and signs the user in. */
  resetPassword: (token: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  setUser: (user: User) => void;
  hydrate: () => void;
}

/** How long sign-out waits for the server to revoke the refresh token. */
export const LOGOUT_REVOKE_TIMEOUT_MS = 1500;

// Every successful sign-in must store the tokens: the API client reads them from localStorage.
function persistSession(set: (partial: Partial<AuthState>) => void, data: AuthTokens) {
  ls.setToken(data.access_token);
  ls.setRefreshToken(data.refresh_token);
  ls.setUser(data.user);
  set({ user: data.user, token: data.access_token, isAuthenticated: true, error: null });
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  token: null,
  isAuthenticated: false,
  isLoading: false,
  error: null,

  hydrate: () => {
    const token = ls.getToken();
    const user = ls.getUser();
    if (token && user) {
      set({ user, token, isAuthenticated: true });
    }
  },

  login: async (email, password) => {
    set({ isLoading: true });
    try {
      persistSession(set, await authService.login(email, password));
    } finally {
      set({ isLoading: false });
    }
  },

  signup: async (email, password, name) => {
    set({ isLoading: true, error: null });
    try {
      await authService.signup(email, password, name);
    } catch (err: any) {
      set({ error: getErrorMessage(err, "Signup failed") });
      throw err;
    } finally {
      set({ isLoading: false });
    }
  },

  loginWithGoogle: async (idToken) => {
    set({ isLoading: true });
    try {
      persistSession(set, await authService.loginWithGoogle(idToken));
    } catch (err: any) {
      set({ error: getErrorMessage(err, "Google Login failed") });
      throw err;
    } finally {
      set({ isLoading: false });
    }
  },

  startDemo: async () => {
    set({ isLoading: true });
    try {
      persistSession(set, await authService.startGuest());
    } finally {
      set({ isLoading: false });
    }
  },

  verifyEmail: async (token) => {
    set({ isLoading: true });
    try {
      persistSession(set, await authService.verifyEmail(token));
    } finally {
      set({ isLoading: false });
    }
  },

  resetPassword: async (token, password) => {
    set({ isLoading: true });
    try {
      persistSession(set, await authService.resetPassword(token, password));
    } finally {
      set({ isLoading: false });
    }
  },

  logout: async () => {
    // Read the refresh token before clearing storage so the server can revoke it.
    const refreshToken = ls.getRefreshToken();
    ls.clear();
    set({ user: null, token: null, isAuthenticated: false });
    // Give the revocation request a moment to complete before the caller navigates away
    // (a page unload can abort it), but never block sign-out on a slow server.
    let timer: ReturnType<typeof setTimeout> | undefined;
    await Promise.race([
      authService.logout(refreshToken).catch(() => {}),
      new Promise<void>((resolve) => {
        timer = setTimeout(resolve, LOGOUT_REVOKE_TIMEOUT_MS);
      }),
    ]);
    clearTimeout(timer);
  },

  setUser: (user) => {
    ls.setUser(user);
    set({ user });
  },
}));

// Hydrate synchronously on store creation
useAuthStore.getState().hydrate();
