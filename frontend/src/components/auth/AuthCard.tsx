import type { ReactNode } from "react";
import Navbar from "../common/Navbar";

interface Props {
  /** Small mono label above the title, like the home page eyebrows. */
  eyebrow: string;
  title: string;
  subtitle?: ReactNode;
  /** Optional illustration shown above the eyebrow (status pages). */
  icon?: ReactNode;
  /** Optional rotated "sticker" on the card's corner. */
  sticker?: string;
  children?: ReactNode;
  /** Rendered under the card, e.g. the demo call-out. */
  after?: ReactNode;
}

/** The shared frame of every auth page: navbar, then one neo-brutalist card. */
export default function AuthCard({
  eyebrow,
  title,
  subtitle,
  icon,
  sticker,
  children,
  after,
}: Props) {
  return (
    <div className="page auth-page">
      <Navbar />
      <main className="mx-auto w-full max-w-[460px] px-4 pb-16 pt-10 sm:px-6 sm:pt-12">
        <section className="auth-form relative" aria-labelledby="auth-card-title">
          {sticker && (
            <span
              aria-hidden="true"
              className="absolute -right-3 -top-4 rotate-6 rounded-full border-3 border-neo-ink bg-neo-green px-3 py-1 font-mono text-[0.7rem] font-medium uppercase tracking-[0.08em] shadow-neo"
            >
              {sticker}
            </span>
          )}
          {icon && <div className="mb-5">{icon}</div>}
          <p className="mb-2 font-mono text-xs uppercase tracking-[0.08em] text-neo-ink/70">
            {eyebrow}
          </p>
          <h1
            id="auth-card-title"
            className="auth-title tracking-[-0.03em] sm:!text-[1.75rem] sm:!leading-tight"
          >
            {title}
          </h1>
          {subtitle && <p className="auth-subtitle">{subtitle}</p>}
          {children}
        </section>
        {after}
      </main>
    </div>
  );
}

/** A square pastel tile holding a status icon (inbox, check, warning). */
export function AuthIcon({
  tone,
  children,
}: {
  tone: "blue" | "green" | "pink";
  children: ReactNode;
}) {
  const bg = { blue: "bg-neo-blue", green: "bg-neo-green", pink: "bg-neo-pink" }[tone];
  return (
    <span
      aria-hidden="true"
      className={`flex h-14 w-14 -rotate-3 items-center justify-center rounded-2xl border-3 border-neo-ink shadow-neo ${bg}`}
    >
      {children}
    </span>
  );
}
