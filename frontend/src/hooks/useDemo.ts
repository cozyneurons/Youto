import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuthStore } from "../store/authStore";
import { useUIStore } from "../store/uiStore";
import { getErrorMessage } from "../utils/errors";

/** Starts a demo session (or resumes the current one) and opens the dashboard. */
export function useStartDemo() {
  const navigate = useNavigate();
  const startDemo = useAuthStore((s) => s.startDemo);
  const [isStarting, setIsStarting] = useState(false);
  const [error, setError] = useState("");

  const start = async () => {
    setError("");
    const { isAuthenticated, user } = useAuthStore.getState();
    // A guest who is already exploring keeps their account (and its quota) instead of using
    // up another one of the day's demo accounts.
    if (isAuthenticated && user?.is_guest) {
      navigate("/dashboard");
      return;
    }
    setIsStarting(true);
    try {
      await startDemo();
      navigate("/dashboard");
    } catch (err) {
      // guest_cap (429) arrives with a friendly message from the API.
      setError(getErrorMessage(err, "We couldn't start the demo. Please try again."));
    } finally {
      setIsStarting(false);
    }
  };

  return { start, isStarting, error };
}

/** Ends the demo session (revoking its refresh token) and opens /signup or /login. */
export function useLeaveDemo() {
  const navigate = useNavigate();
  const logout = useAuthStore((s) => s.logout);
  const closeSignupPrompt = useUIStore((s) => s.closeSignupPrompt);

  return async (to: "/signup" | "/login") => {
    closeSignupPrompt();
    // Navigate first: signing out on a protected page would bounce through /login.
    navigate(to);
    await logout();
  };
}
