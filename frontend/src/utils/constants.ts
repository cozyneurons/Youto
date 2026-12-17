export const API_BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

export const ROUTES = {
  HOME: "/",
  LOGIN: "/login",
  SIGNUP: "/signup",
  DASHBOARD: "/dashboard",
  UPLOAD: "/upload",
  COURSE: (id: number | string) => `/course/${id}`,
  LESSON: (courseId: number | string, lessonId: number | string) =>
    `/course/${courseId}/lesson/${lessonId}`,
  PROFILE: "/profile",
} as const;

export const NOTES_AUTOSAVE_DELAY_MS = 1200;
export const MAX_PLAYLIST_VIDEOS = 300;

// Auth: the API accepts passwords of 8 to 128 characters.
export const PASSWORD_MIN = 8;
export const PASSWORD_MAX = 128;
/** Seconds a visitor waits between two "resend verification email" requests. */
export const RESEND_COOLDOWN_S = 60;
/** How long the "You're in" card shows before the dashboard opens. */
export const VERIFIED_REDIRECT_MS = 1200;

// Guest demo allowance. Keep in step with backend guest_service.GUEST_QUOTA_LIMIT and the
// GUEST_MAX_PLAYLIST_VIDEOS / GUEST_TTL_HOURS defaults in backend/app/config.py.
export const GUEST_MAX_PLAYLIST_VIDEOS = 15;
export const GUEST_TTL_HOURS = 24;
/** One line listing what a demo visitor gets, used wherever the allowance is shown. */
export const GUEST_ALLOWANCE_SHORT = "1 import, 1 AI summary, 1 AI quiz, 1 recommendation";
