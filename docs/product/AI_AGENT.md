# AI agent: planned features and the single agent icon

Status: **planned, not built**. Everything here runs on the free Gemini tier plus the transcripts Youto already fetches (SerpApi, then Supadata). No paid services.

Built today: per-video AI summary, per-video AI quiz (10 MCQs), the "Ask about this video" tutor ([AI_TUTOR.md](./AI_TUTOR.md)), Discover recommendations, Groq phase grouping. Summaries and quizzes are always written in English; the tutor answers in the language of the question.

## The agent icon (design)
**The mascot is built**: see [AI_MASCOT.md](./AI_MASCOT.md). It rests bottom right, its eyes follow the cursor, it can be dragged, it flies to whichever AI feature is working, it leads the guided tour, and clicking it opens a speech bubble with the page's AI actions. The side panel and conversation thread below are still the plan for when the tutor and study coach arrive; the summary and quiz buttons stay where they are, and the bubble offers them too.

One floating button, the Youto agent, is the single entry point for every AI feature.

- **Where**: bottom-right on every signed-in page (above the mobile safe area), with a small mascot face. A dot shows when the agent has something new (a revision plan ready, a flashcard due).
- **Opens**: a panel (side sheet on desktop, bottom sheet on mobile) with actions that depend on the page:
  - Lesson page: Summarise, Quiz me, Ask this video, Make flashcards.
  - Course page: Study coach, What's next.
  - Dashboard: Build a learning path, Weekly digest settings.
- **One conversation thread** per course, so the agent can refer back to earlier answers.
- **Guests** see the same icon; each metered action shows its remaining guest use, and a used-up action opens the sign-up prompt.
- **Accessibility**: a real button with a label ("Open Youto AI"), the panel is a react-aria Dialog, Esc closes, focus returns to the icon.
- **Backend**: one `/api/agent/*` router that dispatches to the existing services (`summary_service`, `quiz_service`) and to the new ones below, with the same per-user rate limits and guest quotas.

## Feature ideas

### 1. Ask this video (tutor): **built**, see [AI_TUTOR.md](./AI_TUTOR.md)
Chat with a video; every answer links to the timestamp it comes from. Built as a chat panel opened from the mascot, saved per user and lesson (not per course), keyword retrieval plus the moment asked about.
- How: retrieve the transcript segments nearest the question (keyword match first, embeddings later), send them with their `start_ms` to Gemini, and ask for answers that cite `[mm:ss]`. The UI turns citations into seek links (`utils/timestampParser.tsx` already parses timestamps).
- Data: `transcript_segments` already stores timestamps.
- Cost: one Gemini call per question; limit per user per hour.

### 2. Study coach: **planned in detail**, see [STUDY_COACH.md](./STUDY_COACH.md)
Looks at quiz mistakes, finds weak topics, and builds a revision plan: moments to re-watch, follow-up quizzes, and spaced reminders.
- How: store each quiz attempt and answer (new `quiz_attempts` table), group wrong answers by topic with one Gemini call, and pick the transcript moments that cover them. Reminders go through the existing notifications and email.
- Cost: one Gemini call per plan.

### 3. Auto learning path
Give a goal ("learn React basics"); the agent picks and orders videos from your library, then checks progress with quizzes.
- How: send titles, descriptions and summaries of the user's lessons to Gemini with the goal; save the ordered list as a course-like path; reuse quizzes as checkpoints.
- Cost: one call per path, plus quizzes.

### 4. Flashcards from mistakes: part of the study coach plan ([STUDY_COACH.md](./STUDY_COACH.md), phase 1)
Every wrong quiz answer becomes a flashcard that comes back on a spaced-repetition schedule (SM-2 style intervals: 1, 3, 7, 14 days).
- How: new `flashcards` table (question, answer, explanation, lesson, due date, ease). No LLM call needed: the quiz already has the explanation.
- Cost: free.

### 5. Weekly digest email
A weekly summary: what you studied, quiz scores, flashcards due, and what to do next.
- How: a weekly cron (`scheduled-jobs.yml`) calls a new `/api/cron/weekly-digest`; the email goes through the existing SMTP setup; one optional Gemini call writes the "what next" line.
- Cost: free (Gmail SMTP limits apply).

## Suggested order
Tutor first, then study coach: together they show the agent reasoning over the user's own data. Flashcards come almost free once quiz attempts are stored. Then the agent icon pulls them under one entry point.
