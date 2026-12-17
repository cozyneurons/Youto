export interface TourStep {
  /** Matches a `data-tour="…"` attribute on the element to highlight. */
  target: string;
  title: string;
  body: string;
}

/**
 * The home page tour. A step whose element isn't on screen (for example the demo button
 * for a signed-in member) is skipped, and the counter shows the steps that are left.
 */
export const TOUR_STEPS: TourStep[] = [
  {
    target: "hero",
    title: "Welcome to Youto",
    body: "Youto turns a YouTube playlist into a course: a learning path, a video player, notes, AI summaries and quizzes.",
  },
  {
    target: "nav-dashboard",
    title: "Your courses",
    body: "The dashboard holds every course you've imported, with your progress through each one.",
  },
  {
    target: "nav-discover",
    title: "Discover",
    body: "Type a topic and the AI picks the best playlist on YouTube for it, ready to import.",
  },
  {
    target: "hero-actions",
    title: "Start here",
    body: "Discover a course, or try the demo with no sign-up: one playlist import, one AI summary, one AI quiz and one recommendation.",
  },
  {
    target: "doomscroll",
    title: "Doomscroll mode",
    body: "Flip this to switch the page between its dark and light look.",
  },
  {
    target: "account",
    title: "Your account",
    body: "Log in or sign up free here. Your account keeps your courses, notes and quiz scores.",
  },
  {
    target: "tour-replay",
    title: "Replay any time",
    body: "Missed something? Press Tour to see this guide again.",
  },
];
