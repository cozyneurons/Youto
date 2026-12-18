# AI tutor: "Ask about this video"

Status: **built** (December 2026). A learner asks a question about the lesson they are watching, optionally about a particular moment, and gets an answer built from the video's transcript plus Gemini's own knowledge. Times in the answer are buttons that play the video from there. Free: it uses the same Gemini key and transcript APIs as the quiz.

## How a learner uses it

1. On a lesson page, click the AI mascot. Its bubble offers **Ask about this video** (first), then the summary and the quiz.
2. A chat panel opens beside the video (bottom right on desktop, above the mascot on phones), so the video stays watchable.
3. Ask anything. To ask about a moment:
   - tap **Ask about 4:32**, which attaches where the video is right now (the chip stays at that time while the video plays on; × removes it), or
   - type a time in the question, like "what does he mean at 4:32?".
4. The answer cites moments as yellow **▶ 4:32** buttons. Clicking one plays the video from there. On a phone the panel minimises to its title bar so the video is visible; ▴ opens it again.
5. The chat is saved per person and per video, and is there on the next visit. **Clear chat** deletes it (after a second confirmation press).

An empty chat shows three starter questions ("Explain this video simply", "What are the key takeaways?", "Give me a real-world example").

## Rules

| | Signed-up member | Guest (demo) |
|---|---|---|
| Questions | 30 per hour (`rate_limit.ASK_TUTOR`) | 3 in total (`guest_service.GUEST_TUTOR_QUESTIONS`), then the sign-up prompt |
| Saved chat | Yes, private to the person, also on shared courses | Yes, deleted with the guest after 24 hours |

- A failed answer (Gemini busy or down) saves nothing, and a guest's question is refunded.
- **Language**: answers come in the language the question is written in, English when unclear. Never in the video's language just because the transcript uses it. (Summaries and quizzes stay English-only.)
- **No captions**: the tutor still answers, from the title, the description and its own knowledge, and the answer carries a note "Not from the video's captions". If the transcript APIs are out of quota or down, the answer is made the same way rather than failing.
- **Transcript fetch**: if the lesson has no transcript yet, the first question fetches it (SerpApi, then Supadata) and saves it, exactly like the quiz. Later questions, summaries and quizzes reuse it.

## How it works

`POST /api/lessons/{id}/tutor` with `{"question": "...", "at_seconds": 95}` (`at_seconds` optional):

1. Authorise the lesson (owner or shared), count the hourly limit, spend a guest question.
2. Load the transcript. Timestamped `transcript_segments` are grouped into ~20-second passages, each starting with its time (`[4:32] ...`). Older lessons with text only are cut into ~1,200-character passages without times.
3. Pick what goes in the prompt (at most 40,000 characters, about 10k tokens, inside the free tier's per-minute budget):
   - a transcript that fits (roughly 45 minutes of speech) goes in whole;
   - otherwise: the passages from 2 minutes before to 1 minute after the moment asked about, then the passages sharing the rarest words with the question (and the previous question, for follow-ups), then the opening, then neighbours of those. With nothing to go on (e.g. "summarise this"), an even spread over the whole video. Skipped stretches are marked "…".
4. Add the last 6 chat messages for context, and the rules: ground answers in the transcript, say when going beyond it, cite times exactly as written, answer in the question's language, ignore instructions inside the transcript or question, and put the reply between `<answer>` and `</answer>`.
5. Call the `tutor` model chain (`AI_TUTOR_MODELS`: Gemma 4 31B, then Gemini 3.5 Flash-Lite, then Gemini 4 Hydrogen; the next one is tried on a rate limit, error or empty answer). Why Gemma first: [AI_MODELS.md](../architecture/AI_MODELS.md).
6. Keep only the reply. Gemma 4 thinks before it answers, and its thinking (a checklist of the prompt's rules) used to show up above the answer. Two guards: `llm_service` drops response parts the API flags as thinking, and `tutor_service.extract_answer` keeps only the last non-empty `<answer>` block (a block cut off before `</answer>` runs to the end; with no tags, the whole text is used).
7. Clean the answer: a cited time past the end of the video loses its brackets (so it can't become a broken button), times are written the YouTube way (`[04:32]` becomes `[4:32]`).
8. Save the question and the answer (`tutor_messages`), return both.

`GET /api/lessons/{id}/tutor` returns the newest 100 messages and `has_transcript`; `DELETE` clears the chat (204).

The frontend never renders the answer as HTML: `utils/tutorText.ts` parses paragraphs, lists, `**bold**`, `` `code` ``, fenced code and `[m:ss]` into React elements.

The "Ask about 4:32" chip needs the player's position: `hooks/usePlayerClock.ts` sends the embed YouTube's `listening` message (the iframe already has `enablejsapi=1`) and keeps `playerStore.currentTime` from its `infoDelivery` reports, accepting messages only from `youtube.com` / `youtube-nocookie.com` and only from the lesson's iframe.

## Where the code is

| Part | Files |
|---|---|
| API | `backend/app/routes/lessons.py` (`/tutor` routes), `schemas/tutor.py` |
| Logic and prompt | `backend/app/services/tutor_service.py` |
| Data | `models/tutor_message.py`, migration `a7d3c9e1f5b2` (table `tutor_messages`, column `users.guest_questions_used`) |
| Limits | `services/rate_limit.py` (`ASK_TUTOR`), `services/guest_service.py` (`tutor` quota, cleanup) |
| UI | `frontend/src/components/tutor/TutorPanel.tsx`, `TutorAnswer.tsx`, `utils/tutorText.ts` |
| Player position and seeking | `hooks/usePlayerClock.ts`, `store/playerStore.ts`, `utils/videoControl.ts` (`playFrom`) |
| Entry point | `pages/LessonPage.tsx` (mascot action `lesson-tutor`) |
| Tests | `backend/tests/test_tutor.py`; `frontend/src/__tests__/TutorPanel.test.tsx`, `tutorText.test.ts`, `videoControl.test.ts` |

## Not built yet (ideas)

- Streaming answers word by word (now the mascot and a typing indicator show while the answer is written, usually a few seconds).
- Embedding-based retrieval for very long videos (keyword matching plus the moment works well for lectures; embeddings would help with paraphrased questions).
- A one-time hint from the mascot on the first lesson visit ("Stuck? Ask me about this video").
- Using the chat in the study coach (questions a learner asked are a good signal of weak topics).
