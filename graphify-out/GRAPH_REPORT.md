# Graph Report - Youto  (2026-12-18)

## Corpus Check
- 282 files · ~312,228 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 19 file(s) not represented in the graph (top: (none) 12, .example 4, .ini 1)

## Summary
- 2523 nodes · 5596 edges · 151 communities (130 shown, 21 thin omitted)
- Extraction: 97% EXTRACTED · 3% INFERRED · 0% AMBIGUOUS · INFERRED: 181 edges (avg confidence: 0.91)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `5fa18202`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- AgentDock.tsx
- guest_service.py
- getErrorMessage
- lessons.py
- test_quiz.py
- with
- extract_video_id_from_url
- NotesPanel.tsx
- authStore.ts
- DiscoverPage.tsx
- main.py
- 🚀 Youto — Production Deployment Guide
- test_tutor.py
- test_auth.py
- CoursePage.tsx
- groups
- test_email_auth.py
- analyze
- tutor_service.py
- account_service.py
- User
- package.json
- Lesson
- constants.ts
- Course
- transcript_providers.py
- youtube_service.py
- config.py
- with
- _regular_user
- test_transcripts.py
- email_service.py
- test_p1_correctness.py
- Project Progress & Changes
- consume_guest_quota
- redis_service.py
- ensure_transcript
- dependencies
- compilerOptions
- test_packaging.py
- config.py
- test_security_regressions.py
- enforce
- Progress
- QuizPanel.tsx
- compilerOptions
- test_rate_limit.py
- logger.py
- fixture
- auth_service.py
- test_google_oauth.py
- Lesson
- auth.py
- _used
- test_guest.py
- TranscriptUnavailable
- test_tutor.py
- RichTextEditor.tsx
- hooks
- TutorPanel.tsx
- steps
- import_playlist_into_course
- test_health.py
- email_service.py
- backend
- QuizPanel.tsx
- call_gemini
- index.ts
- get_transcript
- backend
- postgres
- frontend
- networks
- GuidedTour.tsx
- steps
- test_recommendations.py
- agentStore.ts
- google_oauth_service.py
- Progress.md
- YouTube Course Converter - Complete Architecture
- scripts
- jobs
- ready
- websocket_endpoint
- YouTube Course Converter (Youto)
- Code graph (Graphify)
- CLAUDE.md
- CourseShare
- get_course_progress
- image_tag
- get_activity
- Passage
- get_logger
- vercelConfig.test.ts
- parse_quiz
- Contributing to Youto
- test.yml
- schemas/__init__.py
- withAgent
- test_import_runs_metadata_paced
- Postgres backups
- Feature ideas
- redis
- .oxlintrc.json
- YouTube Course Converter - Backend Architecture
- @vitejs/plugin-react
- build
- permissions
- deploy
- Monid as a YouTube transcript source (parked)
- AgentMascot.tsx
- transcript_api
- services
- depends_on
- healthcheck
- google_oauth_service.py
- SDLC Setup & Cleanup Roadmap
- test_cors.py
- PLAN.md: audit follow-ups (Dec 2026)
- environment
- get_course_progress
- ask
- tsconfig.json
- backup_postgres.sh
- youto-backend
- format_timestamp
- First-visit guided tour
- save_notes
- bug_report.md
- as_user
- jwt
- fake_revocation_store
- React + TypeScript + Vite
- feature_request.md
- generate_lesson_summary
- env
- error_handler.py
- GoogleProfile
- _load_source
- test_smtp_connection_uses_timeout
- _FakeYDL
- AI tutor: "Ask about this video"
- validators.test.ts
- question_moment
- get_me

## God Nodes (most connected - your core abstractions)
1. `User` - 77 edges
2. `Course` - 70 edges
3. `Lesson` - 62 edges
4. `useAuthStore` - 41 edges
5. `getErrorMessage()` - 39 edges
6. `Project Progress & Changes` - 38 edges
7. `react` - 37 edges
8. `TranscriptUnavailable` - 31 edges
9. `react-router-dom` - 31 edges
10. `Progress` - 27 edges

## Surprising Connections (you probably didn't know these)
- `If we adopt it` --references--> `Settings`  [INFERRED]
  docs/research/MONID_TRANSCRIPTS.md → backend/app/config.py
- `8. Auth: Enforce Access-Token Type on Protected Routes (Dec 2026)` --references--> `get_current_user()`  [INFERRED]
  docs/Progress.md → backend/app/middleware/auth_middleware.py
- `22. Email/Password Auth with Verification + Guest Demo (2026-12-16)` --references--> `UserResponse`  [INFERRED]
  docs/Progress.md → backend/app/schemas/user.py
- `23. Transcripts That Work in Production, With Timestamps (2026-12-16)` --references--> `get_transcript()`  [INFERRED]
  docs/Progress.md → backend/app/services/youtube_service.py
- `25. Transcripts from Free APIs, Fetched on Demand; Cookies Removed (2026-12-17)` --references--> `ensure_transcript()`  [INFERRED]
  docs/Progress.md → backend/app/services/transcript_service.py

## Import Cycles
- 2-file cycle: `backend/app/services/transcript_providers.py -> backend/app/services/youtube_service.py -> backend/app/services/transcript_providers.py`

## Communities (151 total, 21 thin omitted)

### Community 0 - "AgentDock.tsx"
Cohesion: 0.15
Nodes (23): AgentDock(), endDrag(), moveHome(), onKeyDown(), onPointerMove(), HIDDEN_ON, measure(), sameRect() (+15 more)

### Community 1 - "guest_service.py"
Cohesion: 0.07
Nodes (11): downgrade(), upgrade(), upgrade(), upgrade(), downgrade(), upgrade(), upgrade(), upgrade() (+3 more)

### Community 2 - "getErrorMessage"
Cohesion: 0.10
Nodes (42): AuthCard(), AuthIcon(), Props, DemoCallout(), GoogleAuth(), Props, AlertIcon(), CheckIcon() (+34 more)

### Community 3 - "lessons.py"
Cohesion: 0.10
Nodes (18): ask_tutor(), clear_tutor_chat(), generate_lesson_quiz(), generate_lesson_summary(), get_course_lessons(), get_lesson(), get_lesson_quiz(), get_lesson_summary() (+10 more)

### Community 4 - "test_quiz.py"
Cohesion: 0.08
Nodes (26): _generate(), parse_quiz(), Quiz, QuizQuestion, gemini(), _lesson(), _quiz_json(), test_gemini_quota_exhausted_is_friendly_503() (+18 more)

### Community 5 - "with"
Cohesion: 0.05
Nodes (44): if, runs-on, steps, timeout-minutes, concurrency, cancel-in-progress, group, if (+36 more)

### Community 6 - "extract_video_id_from_url"
Cohesion: 0.10
Nodes (14): PlaylistExtractRequest, extract_video_id_from_url(), canonical_youtube_url(), scheduled(), test_canonical_accepts(), test_canonical_rejects(), test_extract_rejects_non_youtube_urls(), test_extract_stores_canonical_url() (+6 more)

### Community 7 - "NotesPanel.tsx"
Cohesion: 0.12
Nodes (23): Loading(), PathGraph(), Props, ProgressBar(), Props, Props, VideoNode(), Props (+15 more)

### Community 8 - "authStore.ts"
Cohesion: 0.07
Nodes (26): HeatmapProps, LeetcodeHeatmap(), LEVELS, TOPIC_SUGGESTIONS, api, queue, RetriableRequest, retryWith() (+18 more)

### Community 9 - "DiscoverPage.tsx"
Cohesion: 0.12
Nodes (11): generate_summary(), is_ready(), model_chain(), parse_model_entry(), _provider_ready(), test_summaries_are_always_written_in_english(), test_is_ready_false_without_any_key(), test_model_chain_skips_providers_without_a_key_and_unknown_entries() (+3 more)

### Community 10 - "main.py"
Cohesion: 0.12
Nodes (8): get_current_user(), require_cron_secret(), Base, TranscriptSegment, UserStats, get_db(), reset_db(), _sqlite_foreign_keys()

### Community 11 - "🚀 Youto — Production Deployment Guide"
Cohesion: 0.05
Nodes (37): 10. WebSockets in Production, 11. Production Compose File, 12. Pre-Launch Checklist, 13. Monitoring & Maintenance, 14. Rollback Procedure, 15. Transcripts (SerpApi + Supadata), 1. Architecture Overview (Current), 2.1 Services Used (+29 more)

### Community 12 - "test_tutor.py"
Cohesion: 0.10
Nodes (21): App(), ProtectedRoute(), ErrorBoundary, Props, State, GuestBanner(), Navbar(), HEADLINES (+13 more)

### Community 13 - "test_auth.py"
Cohesion: 0.10
Nodes (25): create_access_token(), create_refresh_token(), verify_token(), _b64url(), _claims(), _hand_built_token(), _me(), _signup_and_verify() (+17 more)

### Community 14 - "CoursePage.tsx"
Cohesion: 0.11
Nodes (16): react-aria-components@^1.19.0, DatePicker(), CourseCard(), CourseGrid(), Props, DashboardPage(), courseService, COURSE_NOT_FOUND_MESSAGE (+8 more)

### Community 15 - "groups"
Cohesion: 0.06
Nodes (33): patterns, patterns, patterns, patterns, actions, base-images, compose-images, google (+25 more)

### Community 16 - "test_email_auth.py"
Cohesion: 0.15
Nodes (34): create_email_verify_token(), create_password_reset_token(), token_from_link(), _last_link(), _login(), _me(), _signup(), test_account_link_tokens_cannot_authenticate() (+26 more)

### Community 17 - "analyze"
Cohesion: 0.06
Nodes (31): name, permissions, runs-on, steps, strategy, timeout-minutes, concurrency, cancel-in-progress (+23 more)

### Community 18 - "tutor_service.py"
Cohesion: 0.15
Nodes (12): call_llm(), generate_course_phases(), _groq_429(), test_default_phase_model_is_not_the_retired_groq_model(), test_empty_answer_moves_to_next_model(), test_every_model_rate_limited_raises_quota_error(), test_model_chains_configurable_from_env(), test_no_configured_model_raises() (+4 more)

### Community 19 - "account_service.py"
Cohesion: 0.15
Nodes (17): authenticate(), create_user_with_stats(), _find_user(), forgot_password(), _frontend_link(), google_sign_in(), _queue_verification_email(), random_password_hash() (+9 more)

### Community 20 - "User"
Cohesion: 0.20
Nodes (8): flushedSaves, LoadState, NotesPanel(), handleGenerateSummary(), Props, SaveStatus, notesService, NOTES_AUTOSAVE_DELAY_MS

### Community 21 - "package.json"
Cohesion: 0.09
Nodes (29): devDependencies, autoprefixer@^10.5.4, jsdom@^29.1.1, oxlint@^1.71.0, postcss@^8.5.19, prettier@^3.10.3, tailwindcss@^3.4.19, @testing-library/jest-dom@^8.0.0 (+21 more)

### Community 22 - "Lesson"
Cohesion: 0.13
Nodes (23): extract_video_task(), _assert_released(), _lesson(), _make_guest(), test_extract_task_keeps_description_written_meanwhile(), test_extract_task_releases_connection(), metadata(), test_generate_summary_keeps_fetched_transcript_when_llm_fails() (+15 more)

### Community 23 - "constants.ts"
Cohesion: 0.21
Nodes (9): Filter, Incident, incidents, API_BASE_URL, GUEST_ALLOWANCE_SHORT, GUEST_MAX_PLAYLIST_VIDEOS, GUEST_TTL_HOURS, RESEND_COOLDOWN_S (+1 more)

### Community 24 - "Course"
Cohesion: 0.08
Nodes (18): Course, cleanup_stuck_imports(), _delete_if_still_processing(), test_generate_summary_fallback_to_description(), test_generate_summary_provider_failure(), foreign_lesson(), own_lesson(), _course_at() (+10 more)

### Community 25 - "transcript_providers.py"
Cohesion: 0.13
Nodes (15): configured_providers(), fetch_from_serpapi(), fetch_from_supadata(), _get(), get_transcript(), _pick_serpapi_alternative(), _serpapi_call(), _serpapi_transcript() (+7 more)

### Community 26 - "youtube_service.py"
Cohesion: 0.21
Nodes (5): _clean_caption_text(), extract_playlist_info(), extract_video_metadata(), test_youtube_service_honours_max_videos(), test_extract_playlist_info_caps_entries()

### Community 27 - "config.py"
Cohesion: 0.16
Nodes (5): _ai_ready(), _build_prompt(), get_recommendation(), get_reddit_sentiment(), search_playlists()

### Community 28 - "with"
Cohesion: 0.08
Nodes (24): with, category, command_timeout, context, exit-code, fingerprint, format, host (+16 more)

### Community 29 - "_regular_user"
Cohesion: 0.20
Nodes (9): import_stubs(), playlist(), _lesson_for(), _regular_user(), test_guest_gets_one_summary(), test_guest_summary_needs_course_access_first(), test_playlist_cap_is_applied_even_if_extractor_ignores_it(), test_regular_summaries_are_not_metered() (+1 more)

### Community 30 - "test_transcripts.py"
Cohesion: 0.12
Nodes (17): backfill_transcripts(), retry_incomplete_extractions(), api_keys(), http(), _lesson(), _segments(), task_db(), test_backfill_skips_lessons_with_a_transcript_or_api_verdict() (+9 more)

### Community 31 - "email_service.py"
Cohesion: 0.23
Nodes (9): delete_expired_guests(), cleanup_expired_guests(), _ago(), _guest_user(), test_cleanup_task_failure_is_logged_not_raised(), test_delete_expired_guests_removes_all_their_data_and_nothing_else(), test_delete_expired_guests_uses_ttl_setting(), test_delete_expired_guests_without_guests_is_noop() (+1 more)

### Community 32 - "test_p1_correctness.py"
Cohesion: 0.11
Nodes (5): test_gemini_models_configurable(), test_notes_and_progress_reject_unknown_or_foreign_lessons(), test_watch_time_bounds(), test_websocket_accepts_joined_friend(), ws_client()

### Community 33 - "Project Progress & Changes"
Cohesion: 0.06
Nodes (32): 10. Cron Endpoints: Dedicated Secret in a Header (Dec 2026), 11. Google OAuth: Fail Closed on Token Verification (Dec 2026), 12. Config: Refuse Insecure SECRET_KEY Outside Development (Dec 2026), 14. Security: Rate Limits on Login and Costly Endpoints (Dec 2026), 15. P1 Correctness Sweep (Dec 2026), 16. Ops: Deploy Ships the Compose File (Dec 2026), 17. CI: Stricter, Cheaper Test Workflow (Dec 2026), 18. Ops: Safer Build & Deploy (Dec 2026) (+24 more)

### Community 34 - "consume_guest_quota"
Cohesion: 0.22
Nodes (5): consume_guest_quota(), create_guest(), _limit_detail(), _reserve_daily_slot(), test_quota_is_noop_for_regular_users()

### Community 35 - "redis_service.py"
Cohesion: 0.06
Nodes (25): recommend(), RecommendationLevel, cache_curriculum(), _connect(), _get(), get_cached_curriculum(), get_client(), incr_with_ttl() (+17 more)

### Community 36 - "ensure_transcript"
Cohesion: 0.11
Nodes (8): get_or_generate_quiz(), quiz_possible(), ensure_transcript(), has_usable_text(), known_to_have_no_transcript(), save_transcript(), transcript_obtainable(), lessons_without_transcript()

### Community 37 - "dependencies"
Cohesion: 0.12
Nodes (16): dependencies, axios@^1.22.0, @internationalized/date@^3.12.2, react@^19.2.7, react-dom@^19.2.7, @react-oauth/google@^0.13.5, react-router-dom@^7.18.7, @tiptap/pm@^3.35.2 (+8 more)

### Community 38 - "compilerOptions"
Cohesion: 0.10
Nodes (19): compilerOptions, allowArbitraryExtensions, allowImportingTsExtensions, erasableSyntaxOnly, jsx, lib, module, moduleDetection (+11 more)

### Community 39 - "test_packaging.py"
Cohesion: 0.18
Nodes (8): _is_excluded(), _load_baseline(), _patterns(), test_baseline_refuses_unstamped_database(), test_dockerignore_excludes_local_secrets_and_data(), test_dockerignore_keeps_every_migration(), test_dockerignore_keeps_runtime_files(), test_matcher_sanity()

### Community 40 - "config.py"
Cohesion: 0.19
Nodes (8): Settings, test_dev_and_test_allow_placeholder_secret_key(), test_production_accepts_strong_secret_key(), test_production_defaults_refuse_to_start(), test_production_refuses_cron_secret_equal_to_signing_key(), test_production_refuses_default_or_short_secret_key(), test_settings_normalizes_postgres_scheme(), test_settings_parses_allowed_origins_variants()

### Community 41 - "test_security_regressions.py"
Cohesion: 0.11
Nodes (12): _isolated_rate_limits(), _login(), _refresh(), revocation_store(), test_password_reset_fails_closed_without_redis(), unavailable(), test_password_reset_revokes_refresh_tokens_issued_before(), test_password_reset_revokes_refresh_tokens_without_password_binding() (+4 more)

### Community 42 - "enforce"
Cohesion: 0.13
Nodes (15): _email_key(), forgot_password(), google_oauth(), login(), resend_verification(), reset_password(), signup(), start_guest() (+7 more)

### Community 43 - "Progress"
Cohesion: 0.09
Nodes (22): check_overdue(), retry_extractions(), Notification, Progress, get_notifications(), mark_notification_read(), _already_notified(), check_overdue_courses_task() (+14 more)

### Community 44 - "QuizPanel.tsx"
Cohesion: 0.31
Nodes (3): extract_playlist(), get_playlist(), my_uploads()

### Community 45 - "compilerOptions"
Cohesion: 0.12
Nodes (16): compilerOptions, allowImportingTsExtensions, erasableSyntaxOnly, lib, module, moduleDetection, noEmit, noFallthroughCasesInSwitch (+8 more)

### Community 46 - "test_rate_limit.py"
Cohesion: 0.10
Nodes (7): _incr_window(), counter(), _FakePipeline, _FakeRedis, test_incr_window_fails_open_on_redis_error(), test_incr_window_uses_redis_pipeline(), tight_limits()

### Community 47 - "logger.py"
Cohesion: 0.25
Nodes (3): recording_client(), recording_session_factory(), sessions()

### Community 48 - "fixture"
Cohesion: 0.13
Nodes (7): auth_client(), client(), override_get_db(), db_session(), memory_password_resets(), memory_rate_limit(), outbox()

### Community 49 - "auth_service.py"
Cohesion: 0.07
Nodes (15): hash_password(), password_fingerprint(), password_fingerprint_matches(), refresh_token_matches_password(), verify_account_link_token(), verify_login_password(), verify_password(), checkpw_calls() (+7 more)

### Community 50 - "test_google_oauth.py"
Cohesion: 0.31
Nodes (11): _good_tokeninfo(), _install(), _login(), test_audience_mismatch_rejected(), test_missing_client_id_returns_503(), test_tokeninfo_client_error_rejected(), test_tokeninfo_network_error_fails_closed(), test_tokeninfo_server_error_fails_closed() (+3 more)

### Community 51 - "Lesson"
Cohesion: 0.11
Nodes (5): Lesson, main(), test_course_progress_and_completion(), test_course_progress_lists_only_callers_completed_lessons(), test_watch_time_and_notes()

### Community 52 - "auth.py"
Cohesion: 0.20
Nodes (16): logout(), refresh_token(), EmailRequest, GoogleOAuthRequest, LogoutRequest, MessageResponse, RefreshRequest, RefreshTokenResponse (+8 more)

### Community 54 - "test_guest.py"
Cohesion: 0.12
Nodes (23): _extract(), guest(), guest_counter(), _isolated_rate_limits(), rec_stubs(), _recommend(), _start_guest(), test_consume_is_single_use_and_refund_restores() (+15 more)

### Community 55 - "TranscriptUnavailable"
Cohesion: 0.24
Nodes (5): _transcript_error(), TranscriptUnavailable, test_api_no_captions_verdict_is_remembered(), none(), quota()

### Community 56 - "test_tutor.py"
Cohesion: 0.19
Nodes (20): _lesson(), test_a_time_typed_in_the_question_is_the_moment(), test_ask_answers_from_the_timestamped_transcript_and_saves_the_chat(), test_attached_moment_is_saved_and_given_to_the_tutor(), test_clear_chat_deletes_only_this_users_chat(), test_deleting_a_course_deletes_its_tutor_chats(), test_empty_chat(), test_expired_guest_cleanup_deletes_tutor_chats() (+12 more)

### Community 57 - "RichTextEditor.tsx"
Cohesion: 0.16
Nodes (11): @tiptap/extension-highlight@^3.35.2, @tiptap/extension-underline@^3.35.2, @tiptap/react@^3.35.2, @tiptap/starter-kit@^3.35.2, MenuBar(), RichTextEditor(), RichTextEditorProps, @tiptap/extension-highlight (+3 more)

### Community 58 - "hooks"
Cohesion: 0.14
Nodes (13): args, entry, exclude, files, id, language, name, pass_filenames (+5 more)

### Community 59 - "TutorPanel.tsx"
Cohesion: 0.29
Nodes (9): dompurify@^3.5.1, html-react-parser@^6.1.5, isTextNode(), processTextNode(), renderRichTextWithTimestamps(), seekVideo(), timeToSeconds(), dompurify (+1 more)

### Community 60 - "steps"
Cohesion: 0.05
Nodes (49): runs-on, services, steps, timeout-minutes, env, runs-on, services, steps (+41 more)

### Community 61 - "import_playlist_into_course"
Cohesion: 0.14
Nodes (7): refund_guest_quota(), import_playlist_into_course(), _phase_map(), PlaylistImportError, extract_videos_paced(), import_playlist_task(), test_paced_runner_waits_between_videos()

### Community 62 - "test_health.py"
Cohesion: 0.31
Nodes (7): _alembic_version(), _drop_alembic_version(), test_not_ready_when_db_is_unstamped(), test_not_ready_when_db_unreachable_hides_error(), test_not_ready_when_stamp_table_is_empty(), test_ready_accepts_unknown_revision(), test_ready_when_db_is_stamped()

### Community 63 - "email_service.py"
Cohesion: 0.19
Nodes (11): _branded_email(), _log_link_for_dev(), _redact_email(), send_account_exists_email(), _send_email(), send_overdue_email(), send_password_reset_email(), send_verification_email() (+3 more)

### Community 64 - "backend"
Cohesion: 0.05
Nodes (49): command, container_name, depends_on, env_file, environment, image, logging, networks (+41 more)

### Community 65 - "QuizPanel.tsx"
Cohesion: 0.15
Nodes (11): LoadState, OPTION_LETTERS, Props, QuizPanel(), generate(), generateButton(), startRun(), quizService (+3 more)

### Community 66 - "call_gemini"
Cohesion: 0.11
Nodes (11): call_gemini(), GeminiQuotaError, _is_quota_error(), _run_chain(), test_call_gemini_tries_every_model_in_gemini_models(), test_call_gemini_raises_quota_error_when_every_model_is_rate_limited(), AI models per feature, Changing a model (+3 more)

### Community 67 - "index.ts"
Cohesion: 0.11
Nodes (22): zustand@^5.0.14, authService, progressService, AuthState, LOGOUT_REVOKE_TIMEOUT_MS, persistSession(), NotificationState, inFlight (+14 more)

### Community 68 - "get_transcript"
Cohesion: 0.18
Nodes (9): get_transcript(), _Resp, test_every_api_out_of_quota_is_quota(), test_no_captions_from_serpapi_doesnt_spend_supadata_credit(), test_serpapi_errors_are_classified(), test_serpapi_falls_back_to_the_best_available_track(), test_supadata_errors_are_classified(), test_supadata_is_the_backup_when_serpapi_is_out_of_quota() (+1 more)

### Community 69 - "backend"
Cohesion: 0.20
Nodes (10): build, command, container_name, env_file, ports, restart, volumes, context (+2 more)

### Community 70 - "postgres"
Cohesion: 0.20
Nodes (10): POSTGRES_DB, POSTGRES_PASSWORD, POSTGRES_USER, container_name, environment, image, ports, restart (+2 more)

### Community 71 - "frontend"
Cohesion: 0.20
Nodes (10): VITE_API_URL, command, container_name, environment, image, ports, restart, volumes (+2 more)

### Community 72 - "networks"
Cohesion: 0.67
Nodes (3): networks, youto-net, driver

### Community 73 - "GuidedTour.tsx"
Cohesion: 0.19
Nodes (16): Box, cardPosition(), findTarget(), GuidedTour(), holeClipPath(), paddedBox(), prefersReducedMotion(), ResolvedStep (+8 more)

### Community 74 - "steps"
Cohesion: 0.24
Nodes (11): steps, steps, AWS_HOST, INPUT_TAG, steps, env, id, if (+3 more)

### Community 75 - "test_recommendations.py"
Cohesion: 0.13
Nodes (3): no_cache(), test_gemini_failure_is_generic_and_not_cached(), upstream()

### Community 76 - "agentStore.ts"
Cohesion: 0.17
Nodes (12): useAgentActions(), AGENT_LINGER_MS, AgentAction, AgentLines, AgentMode, AgentState, clearLinger(), useAgentStore (+4 more)

### Community 78 - "Progress.md"
Cohesion: 0.15
Nodes (8): volumes, postgres_data, redis_data, Guest demo: what visitors can do, name, Reporting a Vulnerability, Security Policy, Security & Secret Hygiene Rules

### Community 79 - "YouTube Course Converter - Complete Architecture"
Cohesion: 0.12
Nodes (16): 🔄 API Request/Response Flow, 🔐 Authentication Flow, ⚙️ BACKEND ARCHITECTURE, Backend Request Flow, 💾 Data Persistence, 🗄️ DATABASE SCHEMA, 🚀 Deployment Pipeline, Example: Upload YouTube Playlist → Generate Course (+8 more)

### Community 80 - "scripts"
Cohesion: 0.22
Nodes (9): scripts, build, dev, format, format:check, lint, preview, test (+1 more)

### Community 81 - "jobs"
Cohesion: 0.25
Nodes (8): jobs, refuse-non-main, test, if, runs-on, timeout-minutes, if, uses

### Community 82 - "ready"
Cohesion: 0.25
Nodes (3): health(), ready(), is_ready()

### Community 84 - "YouTube Course Converter (Youto)"
Cohesion: 0.12
Nodes (16): 1. Clone & configure env, 2. Start all services with Docker Compose, 3. Access, 4. Common Developer Commands (`Makefile`), Architecture & Documentation, Backend, Development without Docker, Environment Variables (+8 more)

### Community 85 - "Code graph (Graphify)"
Cohesion: 0.10
Nodes (16): Code graph (Graphify), Install (once), Not included, Regenerate (after code changes), Use it, What is committed, 🎨 FRONTEND ARCHITECTURE, Frontend Component Hierarchy (+8 more)

### Community 86 - "CLAUDE.md"
Cohesion: 0.14
Nodes (12): Architecture map, Backend, Backend (`backend/app/`), Code graph (Graphify), Coding rules, Commands (repo root), Definition of done, Frontend (+4 more)

### Community 87 - "CourseShare"
Cohesion: 0.09
Nodes (27): CourseShare, User, create_course(), delete_course(), get_course(), get_course_friends(), join_course(), list_courses() (+19 more)

### Community 88 - "get_course_progress"
Cohesion: 0.67
Nodes (3): concurrency, cancel-in-progress, group

### Community 89 - "image_tag"
Cohesion: 0.25
Nodes (8): description, required, image_tag, on, push, workflow_dispatch, branches, inputs

### Community 90 - "get_activity"
Cohesion: 0.18
Nodes (5): get_activity(), get_profile(), get_stats(), ProfileUpdate, update_profile()

### Community 91 - "Passage"
Cohesion: 0.21
Nodes (10): build_prompt(), Passage, render_context(), select_passages(), _Source, _terms(), _long_video(), test_long_transcripts_keep_the_moment_and_the_matching_passages() (+2 more)

### Community 92 - "get_logger"
Cohesion: 0.24
Nodes (5): _build_formatter(), get_logger(), JsonFormatter, test_default_text_logger_formatter(), test_json_logger_formatter()

### Community 93 - "vercelConfig.test.ts"
Cohesion: 0.29
Nodes (5): config, HeaderRule, headers, headers, rewrites

### Community 95 - "Contributing to Youto"
Cohesion: 0.12
Nodes (15): 1. Branching & Workflow, 2. Commit Messages, 3. Local Setup, 4. Before Opening a Pull Request, 5. Database Migrations (Alembic), 6. Pull Request Checklist, Backend, Contributing to Youto (+7 more)

### Community 96 - "test.yml"
Cohesion: 0.15
Nodes (15): concurrency, cancel-in-progress, group, name, on, pull_request, workflow_call, permissions (+7 more)

### Community 97 - "schemas/__init__.py"
Cohesion: 0.32
Nodes (7): BaseResponse, TimestampMixin, CourseProgressResponse, ProgressResponse, ProgressUpdate, WatchTimeUpdate, 33. Security Hardening: Sessions, One-Time Links, Input Bounds (2026-12-18)

### Community 98 - "withAgent"
Cohesion: 0.18
Nodes (12): Accessibility, Adding a new AI feature, Code, Look, Not done yet, The AI mascot, What it does, Where it is (+4 more)

### Community 100 - "Postgres backups"
Cohesion: 0.22
Nodes (9): 1. Pick a provider and create a bucket, 2. Set it up on the host, Optional: encrypted off-site copy (free tier), Postgres backups, Restore, Restore drill (do it once, then every few months), Settings: `/home/ubuntu/youto/.env.backup`, Tests (+1 more)

### Community 101 - "Feature ideas"
Cohesion: 0.22
Nodes (9): 1. Ask this video (tutor), 2. Study coach, 3. Auto learning path, 4. Flashcards from mistakes, 5. Weekly digest email, AI agent: planned features and the single agent icon, Feature ideas, Suggested order (+1 more)

### Community 102 - "redis"
Cohesion: 0.33
Nodes (6): container_name, image, ports, restart, volumes, redis

### Community 103 - ".oxlintrc.json"
Cohesion: 0.33
Nodes (5): plugins, rules, react/only-export-components, react/rules-of-hooks, $schema

### Community 104 - "YouTube Course Converter - Backend Architecture"
Cohesion: 0.22
Nodes (8): 🔄 API Request/Response Flow, 🔐 Authentication Flow, ⚙️ BACKEND ARCHITECTURE, Backend Request Flow, 💾 Data Persistence, 🗄️ DATABASE SCHEMA, Example: Upload YouTube Playlist → Generate Course, YouTube Course Converter - Backend Architecture

### Community 105 - "@vitejs/plugin-react"
Cohesion: 0.33
Nodes (4): vite@^8.4.4, @vitejs/plugin-react@^6.0.3, vite, @vitejs/plugin-react

### Community 106 - "build"
Cohesion: 0.33
Nodes (6): env, needs, runs-on, timeout-minutes, BACKEND_IMAGE, build

### Community 107 - "permissions"
Cohesion: 0.40
Nodes (6): permissions, permissions, permissions, contents, packages, security-events

### Community 108 - "deploy"
Cohesion: 0.33
Nodes (6): environment, if, needs, runs-on, timeout-minutes, deploy

### Community 109 - "Monid as a YouTube transcript source (parked)"
Cohesion: 0.25
Nodes (7): Calling it from the backend, Free tier, If we adopt it, Monid as a YouTube transcript source (parked), Open questions and risks, Transcript endpoint, What Monid is

### Community 110 - "AgentMascot.tsx"
Cohesion: 0.43
Nodes (6): Point, AgentMascot(), EYES, prefersReducedMotion(), Props, AgentMood

### Community 112 - "services"
Cohesion: 0.40
Nodes (4): services, volumes, postgres_data, redis_data

### Community 113 - "depends_on"
Cohesion: 0.40
Nodes (5): depends_on, postgres, redis, condition, condition

### Community 114 - "healthcheck"
Cohesion: 0.40
Nodes (5): interval, retries, test, timeout, healthcheck

### Community 115 - "google_oauth_service.py"
Cohesion: 0.27
Nodes (4): _client(), GoogleAuthError, GoogleUnavailableError, verify_google_access_token()

### Community 116 - "SDLC Setup & Cleanup Roadmap"
Cohesion: 0.29
Nodes (7): Phase 1: Repository & Folder Cleanup, Phase 2: Documentation & Config Alignment, Phase 3: Code Quality, Linting & Pre-Commit Gates, Phase 4: Testing & Coverage, Phase 5: CI/CD Consolidation & GitHub Governance, Phase 6: Developer Experience (DX), SDLC Setup & Cleanup Roadmap

### Community 118 - "PLAN.md: audit follow-ups (Dec 2026)"
Cohesion: 0.29
Nodes (6): Follow-ups from the Dec 2026 hardening review, P0: Security, P1: Correctness, P2: Pipeline / SDLC, P3: Docs & hygiene, PLAN.md: audit follow-ups (Dec 2026)

### Community 119 - "environment"
Cohesion: 0.50
Nodes (4): environment, APP_ENV, DATABASE_URL, REDIS_URL

### Community 120 - "get_course_progress"
Cohesion: 0.24
Nodes (4): get_course_progress(), get_user_stats(), mark_complete(), update_watch_time()

### Community 121 - "ask"
Cohesion: 0.31
Nodes (5): _answer(), ask(), clear_thread(), get_thread(), _recent_history()

### Community 131 - "format_timestamp"
Cohesion: 0.20
Nodes (6): clean_answer(), fix(), format_timestamp(), _match_seconds(), test_clean_answer_normalises_citations_and_drops_impossible_ones(), test_format_timestamp()

### Community 132 - "First-visit guided tour"
Cohesion: 0.33
Nodes (6): Adding a step, Behaviour, Code, First-visit guided tour, How it looks, Steps (`frontend/src/components/tour/tourSteps.ts`)

### Community 133 - "save_notes"
Cohesion: 0.22
Nodes (3): get_notes(), NotesPayload, save_notes()

### Community 134 - "bug_report.md"
Cohesion: 0.33
Nodes (5): Describe the Bug, Environment, Expected Behavior, Logs / Screenshots, Steps to Reproduce

### Community 135 - "as_user"
Cohesion: 0.22
Nodes (4): as_user(), make(), _client_for(), gemini()

### Community 136 - "jwt"
Cohesion: 0.25
Nodes (3): generate_ws_ticket(), _create_account_link_token(), create_ws_ticket()

### Community 138 - "React + TypeScript + Vite"
Cohesion: 0.50
Nodes (3): Expanding the Oxlint configuration, React Compiler, React + TypeScript + Vite

### Community 139 - "feature_request.md"
Cohesion: 0.50
Nodes (3): Motivation / Problem Solved, Proposed Design / Acceptance Criteria, Summary

### Community 140 - "generate_lesson_summary"
Cohesion: 0.32
Nodes (3): _content_error(), generate_lesson_summary(), generate_summary_for_user()

### Community 141 - "env"
Cohesion: 0.67
Nodes (3): env, IMAGE_NAME, REGISTRY

### Community 143 - "GoogleProfile"
Cohesion: 0.33
Nodes (5): GoogleProfile, captured_emails(), google_login(), login(), _isolated_rate_limits()

### Community 144 - "_load_source"
Cohesion: 0.29
Nodes (4): _load_source(), text_passages(), timed_passages(), test_timed_passages_group_caption_lines()

### Community 147 - "AI tutor: "Ask about this video""
Cohesion: 0.33
Nodes (6): AI tutor: "Ask about this video", How a learner uses it, How it works, Not built yet (ideas), Rules, Where the code is

### Community 148 - "validators.test.ts"
Cohesion: 0.53
Nodes (4): handleSubmit(), isStrongPassword(), isValidEmail(), isValidYouTubeUrl()

### Community 149 - "question_moment"
Cohesion: 0.40
Nodes (3): question_moment(), test_invalid_questions_are_422(), test_question_moment()

## Knowledge Gaps
- **1 isolated node(s):** `youto-backend`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1018 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **21 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Project Progress & Changes` connect `Project Progress & Changes` to `schemas/__init__.py`, `call_gemini`, `redis_service.py`, `withAgent`, `extract_video_id_from_url`, `Progress.md`, `tutor_service.py`?**
  _High betweenness centrality (0.325) - this node is a cross-community bridge._
- **Are the 27 inferred relationships involving `User` (e.g. with `get_current_user()` and `create_course()`) actually correct?**
  _`User` has 27 INFERRED edges - model-reasoned connections that need verification._
- **What connects `youto-backend` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `guest_service.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06970128022759602 - nodes in this community are weakly interconnected._
- **Why does `withAgent()` connect `withAgent` to `authStore.ts`, `QuizPanel.tsx`, `User`, `agentStore.ts`?**
  _High betweenness centrality (0.323) - this node is a cross-community bridge._
- **Are the 17 inferred relationships involving `Course` (e.g. with `delete_course()` and `list_courses()`) actually correct?**
  _`Course` has 17 INFERRED edges - model-reasoned connections that need verification._
- **Should `getErrorMessage` be split into smaller, more focused modules?**
  _Cohesion score 0.10384615384615385 - nodes in this community are weakly interconnected._