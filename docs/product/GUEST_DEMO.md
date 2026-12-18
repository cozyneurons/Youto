# Guest demo: what visitors can do

"Try the demo" (home hero, login and sign-up pages) creates a throwaway guest account with no sign-up. Guests can use every page, but the features that cost money or free-tier quota are metered.

| Feature | Guest | Signed-up member |
|---|---|---|
| Playlist import | 1, first 15 videos only (`GUEST_MAX_PLAYLIST_VIDEOS`) | 10 per hour |
| AI summary of a video | 1 | 20 per hour |
| AI quiz (10 questions) | 1 generated quiz; reopening a saved quiz is free | 10 generated per hour; saved quizzes are free |
| AI tutor questions ("Ask about this video") | 3 | 30 per hour |
| Course recommendation (Discover) | 1 uncached | 10 per hour |
| Notes, progress, learning path, player | Yes | Yes |
| Output language of summaries and quizzes | English | English |
| Output language of tutor answers | The question's language (English when unclear) | Same |
| Data kept | Deleted 24 hours after creation (`GUEST_TTL_HOURS`) | Kept |

Hourly limits come from `backend/app/services/rate_limit.py` and apply to guests too.

Other rules:
- At most `GUEST_DAILY_CAP` (default 50) guest accounts are created per UTC day across all visitors. Without Redis, guest creation fails closed (503).
- If a metered call fails (Gemini down, no transcript), the guest's use is refunded.
- Quizzes and summaries need a transcript, fetched on demand from SerpApi, then Supadata. A video without captions gets no quiz, and its summary falls back to the description.
- The tutor answers videos without captions too (from the title and description), so it isn't hidden there.
- When a guest uses up a feature, the API answers 403 `{"code": "guest_limit", "feature": "import" | "summary" | "recommendation" | "quiz" | "tutor"}` and the app opens a "sign up to keep going" modal naming that feature.

Where it's shown in the UI:
- **Guest banner** under the navbar on every page (`GuestBanner.tsx`): the five allowances, the 15-video cap, English summaries and quizzes, and the 24-hour deletion.
- **Home hero** under "Try the demo": a one-line summary (`GUEST_ALLOWANCE_SHORT` in `utils/constants.ts`).
- **Guided tour**, step 4 ("Start here").
- **Sign-up modal** (`SignupPromptModal.tsx`) when a limit is hit.

Keeping it in step: the numbers live in `backend/app/config.py` (`GUEST_*`) and `guest_service.GUEST_QUOTA_LIMIT`. The frontend copies them in `frontend/src/utils/constants.ts`, so change both together.
