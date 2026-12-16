import { useState } from "react";
import { Link } from "react-router-dom";
import AuthCard, { AuthIcon } from "../components/auth/AuthCard";
import { KeyIcon, MailIcon } from "../components/auth/icons";
import { authService } from "../services/authService";
import { getErrorMessage } from "../utils/errors";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [sentTo, setSentTo] = useState<string | null>(null);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setSending(true);
    try {
      await authService.forgotPassword(email.trim());
      setSentTo(email.trim());
    } catch (err) {
      setError(getErrorMessage(err, "We couldn't send the email. Please try again in a moment."));
    } finally {
      setSending(false);
    }
  };

  if (sentTo) {
    return (
      <AuthCard
        eyebrow="Password reset"
        title="Check your inbox"
        icon={
          <AuthIcon tone="blue">
            <MailIcon />
          </AuthIcon>
        }
      >
        <p role="status" className="mt-3 text-[0.95rem] leading-relaxed text-neo-ink/80">
          If an account exists for{" "}
          <strong className="[overflow-wrap:anywhere] font-bold text-neo-ink">{sentTo}</strong>,
          we've sent a link to reset your password. It works for 30 minutes.
        </p>
        <p className="mt-4 text-sm text-neo-ink/70">
          Nothing arrived? Check your spam folder or{" "}
          <button
            type="button"
            className="font-semibold text-neo-ink underline decoration-2 underline-offset-[3px]"
            onClick={() => setSentTo(null)}
          >
            try again
          </button>
          .
        </p>
        <Link to="/login" className="btn btn-primary mt-6 w-full">
          Back to log in
        </Link>
      </AuthCard>
    );
  }

  return (
    <AuthCard
      eyebrow="Password reset"
      title="Forgot your password?"
      subtitle="Enter your email and we'll send you a link to set a new one."
      icon={
        <AuthIcon tone="blue">
          <KeyIcon />
        </AuthIcon>
      }
    >
      {error && (
        <div className="error-banner" role="alert">
          {error}
        </div>
      )}
      <form id="forgot-password-form" onSubmit={handleSubmit}>
        <label className="field-label" htmlFor="forgot-email">
          Email
        </label>
        <input
          id="forgot-email"
          type="email"
          className="field-input"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          placeholder="you@example.com"
          required
          autoComplete="email"
        />
        <button type="submit" className="btn btn-primary btn-lg mt-5 w-full" disabled={sending}>
          {sending ? "Sending…" : "Send reset link"}
        </button>
      </form>
      <p className="auth-footer">
        Remembered it? <Link to="/login">Log in</Link>
      </p>
    </AuthCard>
  );
}
