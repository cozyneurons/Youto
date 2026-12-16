import { useEndDemoOnArrival } from "../hooks/useDemo";
import { useState } from "react";
import { Link } from "react-router-dom";
import AuthCard, { AuthIcon } from "../components/auth/AuthCard";
import DemoCallout from "../components/auth/DemoCallout";
import ResendVerification from "../components/auth/ResendVerification";
import SignupForm from "../components/auth/SignupForm";
import { MailIcon } from "../components/auth/icons";
import { RESEND_COOLDOWN_S } from "../utils/constants";

export default function SignupPage() {
  useEndDemoOnArrival();
  const [sentTo, setSentTo] = useState<string | null>(null);
  const [lastEmail, setLastEmail] = useState("");

  if (sentTo) {
    return (
      <AuthCard
        eyebrow="Almost there"
        title="Check your inbox"
        icon={
          <AuthIcon tone="blue">
            <MailIcon />
          </AuthIcon>
        }
      >
        <p className="mt-3 text-[0.95rem] leading-relaxed text-neo-ink/80">
          We sent a verification link to{" "}
          <strong className="[overflow-wrap:anywhere] font-bold text-neo-ink">{sentTo}</strong>.
          Open it to activate your account. The link works for 24 hours.
        </p>

        <div className="mt-6 rounded-2xl border-3 border-dashed border-neo-ink/40 p-4">
          <p className="mb-3 text-sm font-semibold">No email after a minute or two?</p>
          <ResendVerification email={sentTo} initialCooldown={RESEND_COOLDOWN_S} />
          <p className="text-sm text-neo-ink/70">
            Wrong address?{" "}
            <button
              type="button"
              className="font-semibold text-neo-ink underline decoration-2 underline-offset-[3px]"
              onClick={() => setSentTo(null)}
            >
              Use a different email
            </button>
          </p>
        </div>

        <p className="auth-footer">
          Already verified? <Link to="/login">Log in</Link>
        </p>
      </AuthCard>
    );
  }

  return (
    <AuthCard
      eyebrow="Free forever"
      title="Create your account"
      subtitle="Turn YouTube playlists into courses you actually finish."
      sticker="It's free"
      after={<DemoCallout />}
    >
      <SignupForm
        initialEmail={lastEmail}
        onSent={(email) => {
          setLastEmail(email);
          setSentTo(email);
        }}
      />
    </AuthCard>
  );
}
