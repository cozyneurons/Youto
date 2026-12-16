import { useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { useAuthStore } from "../../store/authStore";
import { getErrorMessage } from "../../utils/errors";
import { PASSWORD_MAX, PASSWORD_MIN } from "../../utils/constants";
import GoogleAuth from "./GoogleAuth";

interface Props {
  /** Called with the address the verification email went to. */
  onSent: (email: string) => void;
  initialEmail?: string;
}

export default function SignupForm({ onSent, initialEmail = "" }: Props) {
  const [name, setName] = useState("");
  const [email, setEmail] = useState(initialEmail);
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const { signup, isLoading } = useAuthStore();
  const location = useLocation();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    if (password.length < PASSWORD_MIN || password.length > PASSWORD_MAX) {
      setError(`Password must be ${PASSWORD_MIN} to ${PASSWORD_MAX} characters.`);
      return;
    }
    try {
      await signup(email.trim(), password, name);
      onSent(email.trim());
    } catch (err) {
      setError(getErrorMessage(err, "Sign up failed. Please try again."));
    }
  };

  return (
    <>
      {error && (
        <div className="error-banner mb-2" role="alert">
          {error}
        </div>
      )}

      <div className="mt-6">
        <GoogleAuth onError={setError} />
      </div>

      <div className="auth-divider !my-6 font-mono uppercase tracking-[0.12em]">or</div>

      <form id="signup-form" onSubmit={handleSubmit}>
        <label className="field-label !mt-0" htmlFor="signup-name">
          Name <span className="font-normal text-neo-ink/60">(optional)</span>
        </label>
        <input
          id="signup-name"
          type="text"
          className="field-input"
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="Your name"
          autoComplete="name"
          maxLength={100}
        />

        <label className="field-label" htmlFor="signup-email">
          Email
        </label>
        <input
          id="signup-email"
          type="email"
          className="field-input"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          placeholder="you@example.com"
          required
          autoComplete="email"
        />

        <label className="field-label" htmlFor="signup-password">
          Password
        </label>
        <input
          id="signup-password"
          type="password"
          className="field-input"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          placeholder="••••••••"
          required
          minLength={PASSWORD_MIN}
          maxLength={PASSWORD_MAX}
          autoComplete="new-password"
          aria-describedby="signup-password-hint"
        />
        <p id="signup-password-hint" className="mt-2 text-xs text-neo-ink/70">
          At least {PASSWORD_MIN} characters. We'll email you a link to confirm it's you.
        </p>

        <button
          id="signup-submit"
          type="submit"
          className="btn btn-primary btn-lg mt-5 w-full"
          disabled={isLoading}
        >
          {isLoading ? "Creating account…" : "Create account"}
        </button>
      </form>

      <p className="auth-footer">
        Already have an account?{" "}
        <Link to="/login" state={location.state}>
          Log in
        </Link>
      </p>
    </>
  );
}
