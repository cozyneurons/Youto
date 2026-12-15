import { create } from "zustand";
import type { AuthTokens, User } from "../types";
import { authService } from "../services/authService";
import { ls } from "../utils/localStorage";

interface AuthState {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  error: string | null;

  login: (email: string, password: string) => Promise<void>;
  signup: (email: string, password: string, name?: string) => Promise<void>;
  loginWithGoogle: (idToken: string) => Promise<void>;
  logout: () => Promise<void>;
  setUser: (user: User) => void;
  hydrate: () => void;
}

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
    set({ isLoading: true });
    try {
      persistSession(set, await authService.signup(email, password, name));
    } catch (err: any) {
      set({ error: err.response?.data?.detail || "Signup failed" });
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
      set({ error: err.response?.data?.detail || "Google Login failed" });
      throw err;
    } finally {
      set({ isLoading: false });
    }
  },

  logout: async () => {
    // Read the refresh token before clearing storage so the server can revoke it.
    authService.logout(ls.getRefreshToken()).catch(() => {});
    ls.clear();
    set({ user: null, token: null, isAuthenticated: false });
  },

  setUser: (user) => {
    ls.setUser(user);
    set({ user });
  },
}));

// Hydrate synchronously on store creation
useAuthStore.getState().hydrate();
