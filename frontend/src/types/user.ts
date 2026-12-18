// Core domain types

export interface User {
  id: number;
  email: string;
  name: string | null;
  avatar_url: string | null;
  created_at: string | null;
  /** Demo account with tiny quotas. Its email is a placeholder and must never be shown. */
  is_guest?: boolean;
}

export interface AuthTokens {
  access_token: string;
  refresh_token: string;
  token_type: string;
  user: User;
}

/** The body of the auth endpoints that answer 202 without signing anyone in. */
export interface MessageResponse {
  message: string;
}

/** Metered features of a demo (guest) account: each once, tutor questions a few times. */
export type GuestFeature = "import" | "summary" | "recommendation" | "quiz" | "tutor";
