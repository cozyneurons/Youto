import { useState } from "react";
import { useNavigate, useLocation, Link } from "react-router-dom";
import { useAuthStore } from "../../store/authStore";
import { getErrorCode, getErrorMessage } from "../../utils/errors";
import GoogleAuth from "./GoogleAuth";
import ResendVerification from "./ResendVerification";

export default function LoginForm() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [unverified, setUnverified] = useState(false);
  const { login, isLoading } = useAuthStore();
  const location = useLocation();
  const navigate = useNavigate();
  const from = location.state?.from || "/dashboard";

  const showError = (message: string) => {
    setUnverified(false);
    setError(message);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setUnverified(false);
    try {
      await login(email.trim(), password);
      navigate(from, { replace: true });
    } catch (err) {
      setError(getErrorMessage(err, "Login failed. Check your email and password."));
      setUnverified(getErrorCode(err) === "email_not_verified");
    }
  };

  return (
    <>
      {error && (
        <div className="error-banner mb-2" role="alert">
          <p>{error}</p>
          {unverified && <ResendVerification email={email} className="mt-3" />}
        </div>
      )}

      <div className="mt-6">
        <GoogleAuth onError={showError} />
      </div>

      <div className="auth-divider !my-6 font-mono uppercase tracking-[0.12em]">or</div>

      <form id="login-form" onSubmit={handleSubmit}>
        <label className="field-label !mt-0" htmlFor="login-email">
          Email
        </label>
        <input
          id="login-email"
          type="email"
          className="field-input"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          placeholder="you@example.com"
          required
          autoComplete="email"
        />

        <label className="field-label" htmlFor="login-password">
          Password
        </label>
        <input
          id="login-password"
          type="password"
          className="field-input"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          placeholder="••••••••"
          required
          autoComplete="current-password"
        />
        <p className="mt-2 text-right text-sm">
          <Link
            to="/forgot-password"
            className="font-semibold underline decoration-2 underline-offset-[3px] hover:text-neo-ink/70"
          >
            Forgot password?
          </Link>
        </p>

        <button
          id="login-submit"
          type="submit"
          className="btn btn-primary btn-lg mt-5 w-full"
          disabled={isLoading}
        >
          {isLoading ? "Logging in…" : "Log in"}
        </button>
      </form>

      <p className="auth-footer">
        New to Youto?{" "}
        <Link to="/signup" state={location.state}>
          Create a free account
        </Link>
      </p>
    </>
  );
}
