# AI models per feature

Every AI feature runs through `llm_service.call_llm(task, prompt)`, which tries the models in
`settings.AI_<TASK>_MODELS` in order. Entries are `gemini:<model>` or `groq:<model>`; a bare
name means Gemini. A model whose provider has no API key is skipped. A 429 (rate limit), an
error or an empty answer moves on to the next model. When every model answered 429 the call
raises `GeminiQuotaError` (the routes turn that into a 503 "busy, try again").

Both keys are free: `GEMINI_API_KEY` (Google AI Studio) and `GROQ_API_KEY` (no card). OpenAI's
own API has no free tier and is not used. Groq's `openai/gpt-oss-*` models are open-weight
models that Groq hosts; they use the Groq key.

## Defaults

| Feature | Setting | 1st | 2nd | 3rd |
|---|---|---|---|---|
| AI summary | `AI_SUMMARY_MODELS` | Gemini 3.5 Flash-Lite | Gemini 3.8 Flash | Gemini 4 Hydrogen |
| Quiz (JSON schema) | `AI_QUIZ_MODELS` | Gemini 3.5 Flash-Lite | Gemini 3.8 Flash | Gemini 4 Hydrogen |
| Recommendations | `AI_RECOMMENDATION_MODELS` | Groq gpt-oss-120b | Gemma 4 31B | Gemini 3.5 Flash-Lite |
| Phase grouping | `AI_PHASES_MODELS` | Groq gpt-oss-20b | Groq gpt-oss-120b | Gemini 3.5 Flash-Lite |
| AI tutor ("Ask about this video") | `AI_TUTOR_MODELS` | Gemma 4 31B | Gemini 3.5 Flash-Lite | Gemini 4 Hydrogen |

Code that doesn't name a feature (`call_gemini`) uses `GEMINI_MODELS`.

## Why this split

Free limits as last seen in December 2026. Google no longer publishes them; check the AI Studio
and Groq consoles. Gemini limits are per Google Cloud project and reset at midnight Pacific.

| Model | Requests/min | Requests/day | Notes |
|---|---|---|---|
| `gemini-3.5-flash-lite` | 15 | 500 | Main model for long transcripts |
| `gemini-3.8-flash` | 5 | 20 | Backup only |
| `gemini-4-hydrogen` | 5 | 20 | Strongest free Gemini; rare or last-resort use |
| `gemma-4-31b-it` | 30 | 14,400 | Biggest free pool; 256K context; knowledge to Jan 2025 |
| Groq `openai/gpt-oss-120b` / `-20b` | 30 | 1,000 | 8K tokens a minute, so short inputs only |

- Summaries and quizzes send up to 60–100K characters of transcript, which does not fit Groq's
  8K tokens a minute, so they stay on Gemini. The quiz relies on Gemini's JSON schema mode.
- Phase grouping and recommendations send short inputs, so Groq takes them and saves Gemini quota.
- The tutor sends up to ~10k tokens of transcript per question and can be asked 30 times an hour
  per user, so it starts on Gemma 4 (14,400 a day) instead of sharing Flash-Lite's 500 with
  summaries and quizzes. Too big for Groq's 8K tokens a minute.
- Groq gpt-oss requests use `reasoning_effort: low` and `include_reasoning: false`.
- Gemma 4 thinks before answering and can't be told not to through the pinned
  `google-generativeai` SDK, which also joins the thinking onto `response.text`. The API flags
  thinking parts (`thought`, Part field 11), so `llm_service._answer_text` drops them for every
  feature. A model that answers with thinking only counts as an empty answer and the next model
  is tried.
- Groq retired `llama-3.1-8b-instant` and `llama-3.3-70b-versatile` for free accounts on
  2026-08-16. Check [Groq deprecations](https://console.groq.com/docs/deprecations) when a
  Groq model starts failing.

## Changing a model

Set the list in `~/youto/.env` and restart the backend, for example:

```
AI_RECOMMENDATION_MODELS=gemini:gemma-4-31b-it,gemini:gemini-3.5-flash-lite
```

No code change or deploy is needed.
