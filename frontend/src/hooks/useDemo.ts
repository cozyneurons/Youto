import { useEffect, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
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

/**
 * Leaves the demo for /signup or /login. The guest is signed out on arrival there
 * (see useEndDemoOnArrival): signing out while a protected page is still mounted
 * makes its route guard redirect to /login, overriding the requested page.
 */
export function useLeaveDemo() {
  const navigate = useNavigate();
  const closeSignupPrompt = useUIStore((s) => s.closeSignupPrompt);

  return (to: "/signup" | "/login") => {
    closeSignupPrompt();
    navigate(to, { state: { endDemo: true } });
  };
}

/** On /signup and /login: ends the demo session (revoking its refresh token) when asked to. */
export function useEndDemoOnArrival() {
  const location = useLocation();
  const navigate = useNavigate();
  const logout = useAuthStore((s) => s.logout);
  const endDemo = (location.state as { endDemo?: boolean } | null)?.endDemo === true;

  useEffect(() => {
    if (!endDemo) return;
    // Drop the flag so a reload or back navigation doesn't sign anyone out again.
    navigate(location.pathname, { replace: true, state: null });
    if (useAuthStore.getState().user?.is_guest) void logout();
  }, [endDemo, location.pathname, logout, navigate]);
}
