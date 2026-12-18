import { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import AuthCard, { AuthIcon } from "../components/auth/AuthCard";
import ResendVerification from "../components/auth/ResendVerification";
import { AlertIcon, CheckIcon } from "../components/auth/icons";
import { useAuthStore } from "../store/authStore";
import { VERIFIED_REDIRECT_MS } from "../utils/constants";
import { getErrorCode, getErrorMessage } from "../utils/errors";

type Status = "verifying" | "verified" | "already-verified" | "failed";

export default function VerifyEmailPage() {
  const [params] = useSearchParams();
  const token = params.get("token") ?? "";
  const verifyEmail = useAuthStore((s) => s.verifyEmail);
  const navigate = useNavigate();
  const [status, setStatus] = useState<Status>(token ? "verifying" : "failed");
  const [error, setError] = useState(
    token ? "" : "This link is missing its code. Open the link from your email again."
  );
  const [email, setEmail] = useState("");
  // StrictMode runs effects twice in development; the token must be sent once.
  const started = useRef(false);

  useEffect(() => {
    if (!token || started.current) return;
    started.current = true;
    verifyEmail(token)
      .then(() => setStatus("verified"))
      .catch((err) => {
        // Links work once; a second click (or a mail scanner) lands here.
        if (getErrorCode(err) === "already_verified") {
          setStatus("already-verified");
          return;
        }
        setError(getErrorMessage(err, "This link is invalid or has expired."));
        setStatus("failed");
      });
  }, [token, verifyEmail]);

  useEffect(() => {
    if (status !== "verified") return;
    const timer = setTimeout(() => navigate("/dashboard", { replace: true }), VERIFIED_REDIRECT_MS);
    return () => clearTimeout(timer);
  }, [status, navigate]);

  if (status === "verifying") {
    return (
      <AuthCard eyebrow="Email verification" title="Verifying your email…">
        <div className="mt-6 flex items-center gap-3" role="status" aria-live="polite">
          <span className="spinner" aria-hidden="true" />
          <span className="text-sm text-neo-ink/80">Hang tight, this takes a second.</span>
        </div>
      </AuthCard>
    );
  }

  if (status === "verified") {
    return (
      <AuthCard
        eyebrow="Email verified"
        title="You're in!"
        icon={
          <AuthIcon tone="green">
            <CheckIcon />
          </AuthIcon>
        }
      >
        <p role="status" aria-live="polite" className="mt-3 text-[0.95rem] text-neo-ink/80">
          Your email is confirmed. Taking you to your dashboard…
        </p>
        <Link to="/dashboard" replace className="btn btn-primary mt-6 w-full">
          Go to my dashboard
        </Link>
      </AuthCard>
    );
  }

  if (status === "already-verified") {
    return (
      <AuthCard
        eyebrow="Email verification"
        title="Already verified"
        icon={
          <AuthIcon tone="green">
            <CheckIcon />
          </AuthIcon>
        }
      >
        <p role="status" className="mt-3 text-[0.95rem] text-neo-ink/80">
          This email is already confirmed. Verification links work once, so log in to continue.
        </p>
        <Link to="/login" replace className="btn btn-primary mt-6 w-full">
          Log in
        </Link>
      </AuthCard>
    );
  }

  return (
    <AuthCard
      eyebrow="Email verification"
      title="That link didn't work"
      icon={
        <AuthIcon tone="pink">
          <AlertIcon />
        </AuthIcon>
      }
    >
      <div className="error-banner" role="alert">
        {error}
      </div>
      <p className="mt-5 text-sm text-neo-ink/80">
        Links expire after 24 hours and only the newest one works. Enter your email and we'll send a
        fresh link.
      </p>
      <label className="field-label" htmlFor="resend-email">
        Email
      </label>
      <input
        id="resend-email"
        type="email"
        className="field-input"
        value={email}
        onChange={(e) => setEmail(e.target.value)}
        placeholder="you@example.com"
        autoComplete="email"
      />
      <ResendVerification
        email={email}
        label="Send a new link"
        className="mt-5"
        buttonClassName="btn btn-primary w-full"
      />
      <p className="auth-footer">
        Already verified? <Link to="/login">Log in</Link>
      </p>
    </AuthCard>
  );
}
