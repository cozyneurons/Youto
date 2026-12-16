import api from "./api";
import type { AuthTokens, MessageResponse, User } from "../types";

export const authService = {
  /** Creates (or re-sends) an unverified account; the user signs in from the email link. */
  signup: async (email: string, password: string, name?: string): Promise<MessageResponse> => {
    const { data } = await api.post<MessageResponse>("/api/auth/signup", {
      email,
      password,
      name: name?.trim() || undefined,
    });
    return data;
  },

  login: async (email: string, password: string): Promise<AuthTokens> => {
    const { data } = await api.post<AuthTokens>("/api/auth/login", { email, password });
    return data;
  },

  loginWithGoogle: async (idToken: string): Promise<AuthTokens> => {
    const { data } = await api.post<AuthTokens>("/api/auth/google-oauth", { id_token: idToken });
    return data;
  },

  verifyEmail: async (token: string): Promise<AuthTokens> => {
    const { data } = await api.post<AuthTokens>("/api/auth/verify-email", { token });
    return data;
  },

  resendVerification: async (email: string): Promise<MessageResponse> => {
    const { data } = await api.post<MessageResponse>("/api/auth/resend-verification", { email });
    return data;
  },

  forgotPassword: async (email: string): Promise<MessageResponse> => {
    const { data } = await api.post<MessageResponse>("/api/auth/forgot-password", { email });
    return data;
  },

  resetPassword: async (token: string, password: string): Promise<AuthTokens> => {
    const { data } = await api.post<AuthTokens>("/api/auth/reset-password", { token, password });
    return data;
  },

  /** Signs in as a fresh demo (guest) account. */
  startGuest: async (): Promise<AuthTokens> => {
    const { data } = await api.post<AuthTokens>("/api/auth/guest");
    return data;
  },

  logout: async (refreshToken: string | null): Promise<void> => {
    if (!refreshToken) return;
    await api.post("/api/auth/logout", { refresh_token: refreshToken });
  },

  getMe: async (): Promise<User> => {
    const { data } = await api.get<User>("/api/auth/me");
    return data;
  },
};
