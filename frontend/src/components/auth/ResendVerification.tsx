import { useEffect, useState } from "react";
import { authService } from "../../services/authService";
import { RESEND_COOLDOWN_S } from "../../utils/constants";
import { getErrorMessage } from "../../utils/errors";

interface Props {
  email: string;
  /** Start with the button cooling down, e.g. right after the first email was sent. */
  initialCooldown?: number;
  label?: string;
  className?: string;
  buttonClassName?: string;
}

/** A "resend verification email" button with a cooldown and a polite status line. */
export default function ResendVerification({
  email,
  initialCooldown = 0,
  label = "Resend verification email",
  className = "",
  buttonClassName = "btn btn-sm",
}: Props) {
  const [cooldown, setCooldown] = useState(initialCooldown);
  const [sending, setSending] = useState(false);
  const [status, setStatus] = useState<{ ok: boolean; text: string } | null>(null);

  useEffect(() => {
    if (cooldown <= 0) return;
    const timer = setTimeout(() => setCooldown((s) => s - 1), 1000);
    return () => clearTimeout(timer);
  }, [cooldown]);

  const resend = async () => {
    setSending(true);
    setStatus(null);
    try {
      await authService.resendVerification(email.trim());
      setStatus({ ok: true, text: "Sent! Check your inbox (and the spam folder)." });
      setCooldown(RESEND_COOLDOWN_S);
    } catch (err) {
      setStatus({
        ok: false,
        text: getErrorMessage(err, "We couldn't send the email. Please try again in a moment."),
      });
    } finally {
      setSending(false);
    }
  };

  return (
    <div className={className}>
      <button
        type="button"
        className={buttonClassName}
        onClick={resend}
        disabled={sending || cooldown > 0 || !email.trim()}
      >
        {sending ? "Sending…" : cooldown > 0 ? `${label} (${cooldown}s)` : label}
      </button>
      <p role="status" aria-live="polite" className="mt-2 min-h-[1.25rem] text-sm font-semibold">
        {status && (
          <span className={status.ok ? "text-neo-ink" : "text-[#a3174f]"}>{status.text}</span>
        )}
      </p>
    </div>
  );
}
