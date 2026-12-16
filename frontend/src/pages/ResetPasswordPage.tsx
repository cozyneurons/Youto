import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import AuthCard, { AuthIcon } from "../components/auth/AuthCard";
import { AlertIcon, KeyIcon } from "../components/auth/icons";
import { useAuthStore } from "../store/authStore";
import { PASSWORD_MAX, PASSWORD_MIN } from "../utils/constants";
import { getErrorCode, getErrorMessage } from "../utils/errors";

const INVALID_LINK = "This link is invalid or has expired.";

export default function ResetPasswordPage() {
  const [params] = useSearchParams();
  const token = params.get("token") ?? "";
  const { resetPassword, isLoading } = useAuthStore();
  const navigate = useNavigate();
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [error, setError] = useState("");
  const [linkError, setLinkError] = useState(token ? "" : INVALID_LINK);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    if (password.length < PASSWORD_MIN || password.length > PASSWORD_MAX) {
      setError(`Password must be ${PASSWORD_MIN} to ${PASSWORD_MAX} characters.`);
      return;
    }
    if (password !== confirm) {
      setError("The two passwords don't match.");
      return;
    }
    try {
      await resetPassword(token, password);
      navigate("/dashboard", { replace: true });
    } catch (err) {
      if (getErrorCode(err) === "invalid_token") {
        setLinkError(getErrorMessage(err, INVALID_LINK));
      } else {
        setError(getErrorMessage(err, "We couldn't save your new password. Please try again."));
      }
    }
  };

  if (linkError) {
    return (
      <AuthCard
        eyebrow="Password reset"
        title="That link didn't work"
        icon={
          <AuthIcon tone="pink">
            <AlertIcon />
          </AuthIcon>
        }
      >
        <div className="error-banner" role="alert">
          {linkError}
        </div>
        <p className="mt-5 text-sm text-neo-ink/80">
          Reset links work for 30 minutes and only once. Request a new one and use the newest email.
        </p>
        <Link to="/forgot-password" className="btn btn-primary mt-6 w-full">
          Request a new link
        </Link>
        <p className="auth-footer">
          Remembered it? <Link to="/login">Log in</Link>
        </p>
      </AuthCard>
    );
  }

  return (
    <AuthCard
      eyebrow="Password reset"
      title="Choose a new password"
      subtitle="You'll be logged in as soon as it's saved."
      icon={
        <AuthIcon tone="green">
          <KeyIcon />
        </AuthIcon>
      }
    >
      {error && (
        <div className="error-banner" role="alert">
          {error}
        </div>
      )}
      <form id="reset-password-form" onSubmit={handleSubmit}>
        <label className="field-label" htmlFor="reset-password">
          New password
        </label>
        <input
          id="reset-password"
          type="password"
          className="field-input"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          placeholder="At least 8 characters"
          required
          minLength={PASSWORD_MIN}
          maxLength={PASSWORD_MAX}
          autoComplete="new-password"
          aria-describedby="reset-password-hint"
        />
        <p id="reset-password-hint" className="mt-2 text-xs text-neo-ink/70">
          At least {PASSWORD_MIN} characters.
        </p>

        <label className="field-label" htmlFor="reset-confirm">
          Confirm password
        </label>
        <input
          id="reset-confirm"
          type="password"
          className="field-input"
          value={confirm}
          onChange={(e) => setConfirm(e.target.value)}
          required
          minLength={PASSWORD_MIN}
          maxLength={PASSWORD_MAX}
          autoComplete="new-password"
        />

        <button type="submit" className="btn btn-primary btn-lg mt-5 w-full" disabled={isLoading}>
          {isLoading ? "Saving…" : "Save and log in"}
        </button>
      </form>
    </AuthCard>
  );
}
