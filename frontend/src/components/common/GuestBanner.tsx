import { useLeaveDemo } from "../../hooks/useDemo";
import { useAuthStore } from "../../store/authStore";
import {
  GUEST_MAX_PLAYLIST_VIDEOS,
  GUEST_TTL_HOURS,
  GUEST_TUTOR_QUESTIONS,
} from "../../utils/constants";

/** Shown under the navbar for the whole demo session. */
export default function GuestBanner() {
  const isGuest = useAuthStore((s) => s.isAuthenticated && !!s.user?.is_guest);
  const leaveDemo = useLeaveDemo();

  if (!isGuest) return null;

  return (
    <aside aria-label="Demo account" className="border-b-3 border-neo-ink bg-neo-yellow">
      <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-3 px-6 py-3">
        <p className="flex min-w-0 flex-1 items-start gap-3 text-sm font-semibold leading-snug sm:items-center">
          <span className="shrink-0 rounded-full border-2 border-neo-ink bg-neo-pink px-2.5 py-0.5 font-mono text-[0.7rem] font-medium uppercase tracking-[0.08em]">
            Demo
          </span>
          <span>
            You're exploring the demo: 1 playlist import (up to {GUEST_MAX_PLAYLIST_VIDEOS} videos),
            1 AI summary, 1 AI quiz, {GUEST_TUTOR_QUESTIONS} AI tutor questions and 1 course
            recommendation are on us. Summaries and quizzes are in English. Demo data is deleted
            after {GUEST_TTL_HOURS} hours.
          </span>
        </p>
        <button type="button" className="btn btn-sm" onClick={() => leaveDemo("/signup")}>
          Sign up free
        </button>
      </div>
    </aside>
  );
}
