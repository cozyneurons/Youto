import { ls } from "./localStorage";

/** End the local session and do a full reload of the login page (resets every store). */
export function redirectToLogin(): void {
  ls.clear();
  window.location.assign("/login");
}
