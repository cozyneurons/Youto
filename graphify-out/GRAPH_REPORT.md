# Graph Report - Youto  (2026-12-18)

## Corpus Check
- 280 files · ~307,238 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 19 file(s) not represented in the graph (top: (none) 12, .example 4, .ini 1)

## Summary
- 2532 nodes · 5772 edges · 142 communities (122 shown, 20 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 307 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `07ac7e1b`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- AgentDock.tsx
- guest_service.py
- getErrorMessage
- get_accessible_lesson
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
- App.tsx
- Course
- transcript_providers.py
- youtube_service.py
- recommendation_service.py
- with
- create_ws_ticket
- test_transcripts.py
- email_service.py
- test_p1_correctness.py
- Project Progress & Changes
- extract_playlist
- redis_service.py
- ensure_transcript
- dependencies
- compilerOptions
- test_packaging.py
- config.py
- test_security_regressions.py
- issue_tokens
- schemas/__init__.py
- QuizPanel.tsx
- compilerOptions
- test_rate_limit.py
- logger.py
- fixture
- auth_service.py
- test_google_oauth.py
- test_recommendations.py
- auth.py
- _used
- test_guest.py
- TranscriptUnavailable
- main.tsx
- RichTextEditor.tsx
- hooks
- TutorPanel.tsx
- steps
- import_playlist_into_course
- test_health.py
- FakeClient
- backend
- RecommendationLevel
- call_gemini
- index.ts
- get_transcript
- backend
- postgres
- frontend
- networks
- GuidedTour.tsx
- steps
- test.yml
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
- error_handler.py
- GoogleProfile
- vercelConfig.test.ts
- parse_quiz
- Contributing to Youto
- fixture
- test_smtp_connection_uses_timeout
- withAgent
- recommend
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
- recording_client
- transcript_api
- services
- depends_on
- healthcheck
- http
- SDLC Setup & Cleanup Roadmap
- test_cors.py
- PLAN.md: audit follow-ups (Dec 2026)
- environment
- get_me
- _regular_user
- tsconfig.json
- backup_postgres.sh
- youto-backend
- test_incr_with_ttl
- First-visit guided tour
- get_notifications
- bug_report.md
- PULL_REQUEST_TEMPLATE.md
- fake_revocation_store
- React + TypeScript + Vite
- feature_request.md
- volumes
- env
- Security Policy

## God Nodes (most connected - your core abstractions)
1. `User` - 126 edges
2. `Lesson` - 90 edges
3. `Course` - 76 edges
4. `getErrorMessage()` - 42 edges
5. `react` - 41 edges
6. `useAuthStore` - 41 edges
7. `TranscriptUnavailable` - 40 edges
8. `Project Progress & Changes` - 37 edges
9. `react-router-dom` - 31 edges
10. `vitest` - 30 edges

## Surprising Connections (you probably didn't know these)
- `If we adopt it` --references--> `Settings`  [INFERRED]
  docs/research/MONID_TRANSCRIPTS.md → backend/app/config.py
- `8. Auth: Enforce Access-Token Type on Protected Routes (Dec 2026)` --references--> `get_current_user()`  [INFERRED]
  docs/Progress.md → backend/app/middleware/auth_middleware.py
- `P0: Security` --references--> `get_current_user()`  [INFERRED]
  PLAN.md → backend/app/middleware/auth_middleware.py
- `P1: Correctness` --references--> `google_oauth()`  [INFERRED]
  PLAN.md → backend/app/routes/auth.py
- `22. Email/Password Auth with Verification + Guest Demo (2026-12-16)` --references--> `UserResponse`  [INFERRED]
  docs/Progress.md → backend/app/schemas/user.py

## Import Cycles
- 2-file cycle: `backend/app/services/transcript_providers.py -> backend/app/services/youtube_service.py -> backend/app/services/transcript_providers.py`

## Communities (142 total, 20 thin omitted)

### Community 0 - "AgentDock.tsx"
Cohesion: 0.13
Nodes (29): AgentDock(), endDrag(), moveHome(), onKeyDown(), onPointerMove(), HIDDEN_ON, measure(), sameRect() (+21 more)

### Community 1 - "guest_service.py"
Cohesion: 0.06
Nodes (15): downgrade(), upgrade(), upgrade(), upgrade(), downgrade(), upgrade(), upgrade(), upgrade() (+7 more)

### Community 2 - "getErrorMessage"
Cohesion: 0.10
Nodes (39): AuthCard(), AuthIcon(), Props, DemoCallout(), GoogleAuth(), Props, AlertIcon(), CheckIcon() (+31 more)

### Community 3 - "get_accessible_lesson"
Cohesion: 0.07
Nodes (20): ask_tutor(), clear_tutor_chat(), generate_lesson_quiz(), generate_lesson_summary(), get_lesson(), get_lesson_quiz(), get_lesson_summary(), get_tutor_chat() (+12 more)

### Community 4 - "test_quiz.py"
Cohesion: 0.16
Nodes (20): _lesson(), _quiz_json(), test_gemini_quota_exhausted_is_friendly_503(), test_generate_quiz_sends_transcript_with_json_schema(), test_generation_is_rate_limited_but_saved_quizzes_are_not(), test_get_quiz_before_generation(), test_guest_gets_one_quiz_and_failures_are_refunded(), override_get_db() (+12 more)

### Community 5 - "with"
Cohesion: 0.05
Nodes (44): if, runs-on, steps, timeout-minutes, concurrency, cancel-in-progress, group, if (+36 more)

### Community 6 - "extract_video_id_from_url"
Cohesion: 0.08
Nodes (16): PlaylistExtractRequest, extract_video_id_from_url(), canonical_youtube_url(), scheduled(), test_canonical_accepts(), test_canonical_rejects(), test_extract_rejects_non_youtube_urls(), test_extract_stores_canonical_url() (+8 more)

### Community 7 - "NotesPanel.tsx"
Cohesion: 0.13
Nodes (15): flushedSaves, LoadState, NotesPanel(), handleGenerateSummary(), Props, SaveStatus, notesService, API_BASE_URL (+7 more)

### Community 8 - "authStore.ts"
Cohesion: 0.10
Nodes (26): api, queue, RetriableRequest, retryWith(), Waiter, authService, AuthState, LOGOUT_REVOKE_TIMEOUT_MS (+18 more)

### Community 9 - "DiscoverPage.tsx"
Cohesion: 0.10
Nodes (21): DiscoverPage(), handleImport(), handleImportUrl(), handleSearch(), startImport(), LEVELS, TOPIC_SUGGESTIONS, handleSubmit() (+13 more)

### Community 10 - "main.py"
Cohesion: 0.13
Nodes (5): get_current_user(), NotificationResponse, get_db(), reset_db(), _sqlite_foreign_keys()

### Community 11 - "🚀 Youto — Production Deployment Guide"
Cohesion: 0.05
Nodes (37): 10. WebSockets in Production, 11. Production Compose File, 12. Pre-Launch Checklist, 13. Monitoring & Maintenance, 14. Rollback Procedure, 15. Transcripts (SerpApi + Supadata), 1. Architecture Overview (Current), 2.1 Services Used (+29 more)

### Community 12 - "test_tutor.py"
Cohesion: 0.05
Nodes (46): build_prompt(), clean_answer(), fix(), format_timestamp(), _match_seconds(), Passage, render_context(), select_passages() (+38 more)

### Community 13 - "test_auth.py"
Cohesion: 0.09
Nodes (28): create_access_token(), create_refresh_token(), verify_token(), _b64url(), _claims(), _hand_built_token(), _me(), _signup_and_verify() (+20 more)

### Community 14 - "CoursePage.tsx"
Cohesion: 0.07
Nodes (33): react-aria-components@^1.19.0, DatePicker(), Loading(), PathGraph(), Props, ProgressBar(), Props, Props (+25 more)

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
Cohesion: 0.11
Nodes (12): TutorMessage, is_gemini_ready(), get_or_generate_quiz(), quiz_possible(), has_usable_text(), _answer(), ask(), clear_thread() (+4 more)

### Community 19 - "account_service.py"
Cohesion: 0.12
Nodes (19): authenticate(), create_user_with_stats(), _find_user(), forgot_password(), _frontend_link(), google_sign_in(), _queue_verification_email(), random_password_hash() (+11 more)

### Community 20 - "User"
Cohesion: 0.10
Nodes (21): User, create_course(), delete_course(), get_course(), get_course_friends(), join_course(), list_courses(), share_course() (+13 more)

### Community 21 - "package.json"
Cohesion: 0.09
Nodes (29): devDependencies, autoprefixer@^10.5.4, jsdom@^29.1.1, oxlint@^1.71.0, postcss@^8.5.19, prettier@^3.10.3, tailwindcss@^3.4.19, @testing-library/jest-dom@^8.0.0 (+21 more)

### Community 22 - "Lesson"
Cohesion: 0.10
Nodes (30): Lesson, _assert_released(), _lesson(), _make_guest(), test_extract_task_keeps_description_written_meanwhile(), test_extract_task_releases_connection(), metadata(), test_generate_summary_keeps_fetched_transcript_when_llm_fails() (+22 more)

### Community 23 - "App.tsx"
Cohesion: 0.11
Nodes (22): App(), ProtectedRoute(), ErrorBoundary, Props, State, GuestBanner(), Navbar(), useProgress() (+14 more)

### Community 24 - "Course"
Cohesion: 0.06
Nodes (32): check_overdue(), retry_extractions(), Course, Notification, Progress, delete_expired_guests(), _already_notified(), check_overdue_courses_task() (+24 more)

### Community 25 - "transcript_providers.py"
Cohesion: 0.14
Nodes (14): configured_providers(), fetch_from_serpapi(), fetch_from_supadata(), _get(), get_transcript(), _pick_serpapi_alternative(), _serpapi_call(), _serpapi_transcript() (+6 more)

### Community 26 - "youtube_service.py"
Cohesion: 0.17
Nodes (6): _content_error(), generate_lesson_summary(), _clean_caption_text(), extract_playlist_info(), extract_video_metadata(), test_youtube_service_honours_max_videos()

### Community 27 - "recommendation_service.py"
Cohesion: 0.14
Nodes (5): _build_prompt(), _configure_gemini(), get_recommendation(), get_reddit_sentiment(), search_playlists()

### Community 28 - "with"
Cohesion: 0.08
Nodes (24): with, category, command_timeout, context, exit-code, fingerprint, format, host (+16 more)

### Community 30 - "test_transcripts.py"
Cohesion: 0.15
Nodes (16): transcript_obtainable(), extract_video_task(), extract_videos_paced(), retry_incomplete_extractions(), _lesson(), _segments(), test_api_no_captions_verdict_is_remembered(), test_backfill_skips_lessons_with_a_transcript_or_api_verdict() (+8 more)

### Community 31 - "email_service.py"
Cohesion: 0.19
Nodes (12): _branded_email(), _log_link_for_dev(), _redact_email(), send_account_exists_email(), _send_email(), send_overdue_email(), send_password_reset_email(), send_verification_email() (+4 more)

### Community 32 - "test_p1_correctness.py"
Cohesion: 0.13
Nodes (3): test_notes_and_progress_reject_unknown_or_foreign_lessons(), test_watch_time_bounds(), test_websocket_accepts_joined_friend()

### Community 33 - "Project Progress & Changes"
Cohesion: 0.06
Nodes (31): 10. Cron Endpoints: Dedicated Secret in a Header (Dec 2026), 11. Google OAuth: Fail Closed on Token Verification (Dec 2026), 12. Config: Refuse Insecure SECRET_KEY Outside Development (Dec 2026), 13. Auth: Logout Revokes the Refresh Token (Dec 2026), 14. Security: Rate Limits on Login and Costly Endpoints (Dec 2026), 15. P1 Correctness Sweep (Dec 2026), 16. Ops: Deploy Ships the Compose File (Dec 2026), 17. CI: Stricter, Cheaper Test Workflow (Dec 2026) (+23 more)

### Community 34 - "extract_playlist"
Cohesion: 0.14
Nodes (6): extract_playlist(), consume_guest_quota(), create_guest(), _limit_detail(), generate_summary_for_user(), test_quota_is_noop_for_regular_users()

### Community 35 - "redis_service.py"
Cohesion: 0.10
Nodes (16): logout(), _reserve_daily_slot(), _connect(), consume_refresh_token(), _get(), get_cached_curriculum(), get_client(), incr_with_ttl() (+8 more)

### Community 36 - "ensure_transcript"
Cohesion: 0.16
Nodes (7): ensure_transcript(), known_to_have_no_transcript(), save_transcript(), _load_source(), backfill_transcripts(), lessons_without_transcript(), main()

### Community 37 - "dependencies"
Cohesion: 0.12
Nodes (17): dependencies, axios@^1.22.0, dompurify@^3.5.1, html-react-parser@^6.1.5, @internationalized/date@^3.12.2, react@^19.2.7, @react-oauth/google@^0.13.5, react-router-dom@^7.18.7 (+9 more)

### Community 38 - "compilerOptions"
Cohesion: 0.10
Nodes (19): compilerOptions, allowArbitraryExtensions, allowImportingTsExtensions, erasableSyntaxOnly, jsx, lib, module, moduleDetection (+11 more)

### Community 39 - "test_packaging.py"
Cohesion: 0.18
Nodes (8): _is_excluded(), _load_baseline(), _patterns(), test_baseline_refuses_unstamped_database(), test_dockerignore_excludes_local_secrets_and_data(), test_dockerignore_keeps_every_migration(), test_dockerignore_keeps_runtime_files(), test_matcher_sanity()

### Community 40 - "config.py"
Cohesion: 0.16
Nodes (9): Settings, test_dev_and_test_allow_placeholder_secret_key(), test_production_accepts_strong_secret_key(), test_production_defaults_refuse_to_start(), test_production_refuses_cron_secret_equal_to_signing_key(), test_production_refuses_default_or_short_secret_key(), test_settings_normalizes_postgres_scheme(), test_settings_parses_allowed_origins_variants() (+1 more)

### Community 41 - "test_security_regressions.py"
Cohesion: 0.11
Nodes (13): _isolated_rate_limits(), _login(), _refresh(), revocation_store(), test_password_reset_fails_closed_without_redis(), unavailable(), test_password_reset_revokes_refresh_tokens_issued_before(), test_password_reset_revokes_refresh_tokens_without_password_binding() (+5 more)

### Community 42 - "issue_tokens"
Cohesion: 0.18
Nodes (9): _email_key(), forgot_password(), login(), resend_verification(), reset_password(), signup(), start_guest(), verify_email() (+1 more)

### Community 43 - "schemas/__init__.py"
Cohesion: 0.17
Nodes (11): BaseResponse, TimestampMixin, CourseProgressResponse, ProgressResponse, ProgressUpdate, WatchTimeUpdate, AskTutorRequest, AskTutorResponse (+3 more)

### Community 44 - "QuizPanel.tsx"
Cohesion: 0.15
Nodes (11): LoadState, OPTION_LETTERS, Props, QuizPanel(), generate(), generateButton(), startRun(), quizService (+3 more)

### Community 45 - "compilerOptions"
Cohesion: 0.12
Nodes (16): compilerOptions, allowImportingTsExtensions, erasableSyntaxOnly, lib, module, moduleDetection, noEmit, noFallthroughCasesInSwitch (+8 more)

### Community 46 - "test_rate_limit.py"
Cohesion: 0.08
Nodes (12): enforce(), _incr_window(), Limit, test_signup_is_limited_per_email(), counter(), _FakePipeline, _FakeRedis, test_enforce_allows_up_to_limit_then_429() (+4 more)

### Community 47 - "logger.py"
Cohesion: 0.24
Nodes (5): _build_formatter(), get_logger(), JsonFormatter, test_default_text_logger_formatter(), test_json_logger_formatter()

### Community 48 - "fixture"
Cohesion: 0.13
Nodes (7): auth_client(), client(), override_get_db(), db_session(), memory_password_resets(), memory_rate_limit(), outbox()

### Community 49 - "auth_service.py"
Cohesion: 0.07
Nodes (14): require_cron_secret(), _create_account_link_token(), hash_password(), password_fingerprint(), verify_login_password(), verify_password(), checkpw_calls(), test_login_still_accepts_existing_short_password() (+6 more)

### Community 50 - "test_google_oauth.py"
Cohesion: 0.31
Nodes (11): _good_tokeninfo(), _install(), _login(), test_audience_mismatch_rejected(), test_missing_client_id_returns_503(), test_tokeninfo_client_error_rejected(), test_tokeninfo_network_error_fails_closed(), test_tokeninfo_server_error_fails_closed() (+3 more)

### Community 51 - "test_recommendations.py"
Cohesion: 0.13
Nodes (3): no_cache(), test_gemini_failure_is_generic_and_not_cached(), upstream()

### Community 52 - "auth.py"
Cohesion: 0.26
Nodes (14): refresh_token(), EmailRequest, GoogleOAuthRequest, LogoutRequest, MessageResponse, RefreshRequest, RefreshTokenResponse, ResetPasswordRequest (+6 more)

### Community 53 - "_used"
Cohesion: 0.22
Nodes (9): _recommend(), test_cleanup_task_failure_is_logged_not_raised(), test_crashing_guest_recommendation_is_refunded(), boom(), test_failed_guest_recommendation_is_refunded(), test_failed_guest_summary_is_refunded(), test_guest_gets_one_recommendation_cached_ones_are_free(), test_regular_recommendations_are_not_metered() (+1 more)

### Community 54 - "test_guest.py"
Cohesion: 0.16
Nodes (19): _ago(), _extract(), guest(), _guest_user(), _start_guest(), test_consume_is_single_use_and_refund_restores(), test_delete_expired_guests_uses_ttl_setting(), test_delete_expired_guests_without_guests_is_noop() (+11 more)

### Community 55 - "TranscriptUnavailable"
Cohesion: 0.19
Nodes (8): _transcript_error(), TranscriptUnavailable, none(), test_backfill_stops_when_quota_runs_out(), quota(), quota(), test_serpapi_errors_are_classified(), test_supadata_errors_are_classified()

### Community 56 - "main.tsx"
Cohesion: 0.18
Nodes (4): react-dom@^19.2.7, HeatmapProps, LeetcodeHeatmap(), react-dom

### Community 57 - "RichTextEditor.tsx"
Cohesion: 0.16
Nodes (11): @tiptap/extension-highlight@^3.35.2, @tiptap/extension-underline@^3.35.2, @tiptap/react@^3.35.2, @tiptap/starter-kit@^3.35.2, MenuBar(), RichTextEditor(), RichTextEditorProps, @tiptap/extension-highlight (+3 more)

### Community 58 - "hooks"
Cohesion: 0.14
Nodes (13): args, entry, exclude, files, id, language, name, pass_filenames (+5 more)

### Community 59 - "TutorPanel.tsx"
Cohesion: 0.06
Nodes (45): AI tutor: "Ask about this video", How a learner uses it, How it works, Not built yet (ideas), Rules, Where the code is, Inlines(), TimeButton() (+37 more)

### Community 60 - "steps"
Cohesion: 0.05
Nodes (49): runs-on, services, steps, timeout-minutes, env, runs-on, services, steps (+41 more)

### Community 61 - "import_playlist_into_course"
Cohesion: 0.18
Nodes (4): generate_course_phases(), import_playlist_into_course(), _phase_map(), PlaylistImportError

### Community 62 - "test_health.py"
Cohesion: 0.31
Nodes (7): _alembic_version(), _drop_alembic_version(), test_not_ready_when_db_is_unstamped(), test_not_ready_when_db_unreachable_hides_error(), test_not_ready_when_stamp_table_is_empty(), test_ready_accepts_unknown_revision(), test_ready_when_db_is_stamped()

### Community 63 - "FakeClient"
Cohesion: 0.29
Nodes (3): FakeClient, from_url(), fake_from_url()

### Community 64 - "backend"
Cohesion: 0.05
Nodes (49): command, container_name, depends_on, env_file, environment, image, logging, networks (+41 more)

### Community 66 - "call_gemini"
Cohesion: 0.11
Nodes (9): call_gemini(), GeminiQuotaError, generate_summary(), test_summaries_are_always_written_in_english(), test_summary_and_recommendations_share_model_list(), test_call_gemini_raises_quota_error_when_every_model_is_rate_limited(), test_call_gemini_tries_the_given_models(), 24. AI Quizzes per Video (2026-12-17) (+1 more)

### Community 67 - "index.ts"
Cohesion: 0.12
Nodes (20): zustand@^5.0.14, HEADLINES, SignupPromptModal(), useLeaveDemo(), progressService, NotificationState, useNotificationStore, inFlight (+12 more)

### Community 68 - "get_transcript"
Cohesion: 0.22
Nodes (8): get_transcript(), _Resp, test_every_api_out_of_quota_is_quota(), test_no_captions_from_serpapi_doesnt_spend_supadata_credit(), test_serpapi_falls_back_to_the_best_available_track(), test_supadata_is_the_backup_when_serpapi_is_out_of_quota(), test_without_api_keys_nothing_is_called(), 23. Transcripts That Work in Production, With Timestamps (2026-12-16)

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

### Community 75 - "test.yml"
Cohesion: 0.15
Nodes (15): concurrency, cancel-in-progress, group, name, on, pull_request, workflow_call, permissions (+7 more)

### Community 76 - "agentStore.ts"
Cohesion: 0.17
Nodes (12): useAgentActions(), AGENT_LINGER_MS, AgentAction, AgentLines, AgentMode, AgentState, clearLinger(), useAgentStore (+4 more)

### Community 77 - "google_oauth_service.py"
Cohesion: 0.24
Nodes (5): google_oauth(), _client(), GoogleAuthError, GoogleUnavailableError, verify_google_access_token()

### Community 78 - "Progress.md"
Cohesion: 0.20
Nodes (5): Guest demo: what visitors can do, concurrency, cancel-in-progress, group, name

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
Cohesion: 0.13
Nodes (13): CourseShare, other_course(), _read_routes(), test_joined_friend_can_read_course_and_lessons(), test_owner_can_read_own_course(), test_stranger_cannot_mint_share_link(), test_stranger_cannot_read_course_or_lessons(), test_unclaimed_share_link_grants_no_access() (+5 more)

### Community 88 - "get_course_progress"
Cohesion: 0.24
Nodes (4): get_course_progress(), get_user_stats(), mark_complete(), update_watch_time()

### Community 89 - "image_tag"
Cohesion: 0.25
Nodes (8): description, required, image_tag, on, push, workflow_dispatch, branches, inputs

### Community 90 - "get_activity"
Cohesion: 0.18
Nodes (5): get_activity(), get_profile(), get_stats(), ProfileUpdate, update_profile()

### Community 92 - "GoogleProfile"
Cohesion: 0.33
Nodes (5): GoogleProfile, captured_emails(), google_login(), login(), _isolated_rate_limits()

### Community 93 - "vercelConfig.test.ts"
Cohesion: 0.29
Nodes (5): config, HeaderRule, headers, headers, rewrites

### Community 94 - "parse_quiz"
Cohesion: 0.27
Nodes (4): _generate(), parse_quiz(), Quiz, QuizQuestion

### Community 95 - "Contributing to Youto"
Cohesion: 0.18
Nodes (11): 1. Branching & Workflow, 2. Commit Messages, 3. Local Setup, 4. Before Opening a Pull Request, 5. Database Migrations (Alembic), 6. Pull Request Checklist, Backend, Contributing to Youto (+3 more)

### Community 96 - "fixture"
Cohesion: 0.20
Nodes (6): guest_counter(), import_stubs(), playlist(), _isolated_rate_limits(), rec_stubs(), summary_stubs()

### Community 98 - "withAgent"
Cohesion: 0.20
Nodes (11): Accessibility, Adding a new AI feature, Code, Look, Not done yet, The AI mascot, What it does, Where it is (+3 more)

### Community 99 - "recommend"
Cohesion: 0.14
Nodes (6): recommend(), refund_guest_quota(), cache_curriculum(), _set(), import_playlist_task(), test_import_runs_metadata_paced()

### Community 100 - "Postgres backups"
Cohesion: 0.22
Nodes (9): 1. Pick a provider and create a bucket, 2. Set it up on the host, Optional: encrypted off-site copy (free tier), Postgres backups, Restore, Restore drill (do it once, then every few months), Settings: `/home/ubuntu/youto/.env.backup`, Tests (+1 more)

### Community 101 - "Feature ideas"
Cohesion: 0.22
Nodes (9): 1. Ask this video (tutor): **built**, see [AI_TUTOR.md](./AI_TUTOR.md), 2. Study coach, 3. Auto learning path, 4. Flashcards from mistakes, 5. Weekly digest email, AI agent: planned features and the single agent icon, Feature ideas, Suggested order (+1 more)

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

### Community 110 - "recording_client"
Cohesion: 0.25
Nodes (3): recording_client(), recording_session_factory(), sessions()

### Community 112 - "services"
Cohesion: 0.40
Nodes (4): services, volumes, postgres_data, redis_data

### Community 113 - "depends_on"
Cohesion: 0.40
Nodes (5): depends_on, postgres, redis, condition, condition

### Community 114 - "healthcheck"
Cohesion: 0.40
Nodes (5): interval, retries, test, timeout, healthcheck

### Community 115 - "http"
Cohesion: 0.29
Nodes (3): api_keys(), http(), task_db()

### Community 116 - "SDLC Setup & Cleanup Roadmap"
Cohesion: 0.29
Nodes (7): Phase 1: Repository & Folder Cleanup, Phase 2: Documentation & Config Alignment, Phase 3: Code Quality, Linting & Pre-Commit Gates, Phase 4: Testing & Coverage, Phase 5: CI/CD Consolidation & GitHub Governance, Phase 6: Developer Experience (DX), SDLC Setup & Cleanup Roadmap

### Community 118 - "PLAN.md: audit follow-ups (Dec 2026)"
Cohesion: 0.29
Nodes (6): Follow-ups from the Dec 2026 hardening review, P0: Security, P1: Correctness, P2: Pipeline / SDLC, P3: Docs & hygiene, PLAN.md: audit follow-ups (Dec 2026)

### Community 119 - "environment"
Cohesion: 0.50
Nodes (4): environment, APP_ENV, DATABASE_URL, REDIS_URL

### Community 121 - "_regular_user"
Cohesion: 0.33
Nodes (7): _lesson_for(), _regular_user(), test_guest_gets_one_summary(), test_guest_summary_needs_course_access_first(), test_playlist_cap_is_applied_even_if_extractor_ignores_it(), test_regular_summaries_are_not_metered(), _videos()

### Community 132 - "First-visit guided tour"
Cohesion: 0.29
Nodes (6): Adding a step, Behaviour, Code, First-visit guided tour, How it looks, Steps (`frontend/src/components/tour/tourSteps.ts`)

### Community 134 - "bug_report.md"
Cohesion: 0.33
Nodes (5): Describe the Bug, Environment, Expected Behavior, Logs / Screenshots, Steps to Reproduce

### Community 135 - "PULL_REQUEST_TEMPLATE.md"
Cohesion: 0.40
Nodes (4): Related Issue / Docs, Summary, Type of Change, Verification Checklist

### Community 138 - "React + TypeScript + Vite"
Cohesion: 0.50
Nodes (3): Expanding the Oxlint configuration, React Compiler, React + TypeScript + Vite

### Community 139 - "feature_request.md"
Cohesion: 0.50
Nodes (3): Motivation / Problem Solved, Proposed Design / Acceptance Criteria, Summary

### Community 140 - "volumes"
Cohesion: 0.67
Nodes (3): volumes, postgres_data, redis_data

### Community 141 - "env"
Cohesion: 0.67
Nodes (3): env, IMAGE_NAME, REGISTRY

### Community 142 - "Security Policy"
Cohesion: 0.67
Nodes (3): Reporting a Vulnerability, Security Policy, Security & Secret Hygiene Rules

## Knowledge Gaps
- **1 isolated node(s):** `youto-backend`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1007 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **20 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Project Progress & Changes` connect `Project Progress & Changes` to `call_gemini`, `withAgent`, `get_transcript`, `extract_video_id_from_url`, `schemas/__init__.py`, `Progress.md`?**
  _High betweenness centrality (0.271) - this node is a cross-community bridge._
- **Are the 76 inferred relationships involving `User` (e.g. with `get_current_user()` and `get_me()`) actually correct?**
  _`User` has 76 INFERRED edges - model-reasoned connections that need verification._
- **What connects `youto-backend` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `AgentDock.tsx` be split into smaller, more focused modules?**
  _Cohesion score 0.12612612612612611 - nodes in this community are weakly interconnected._
- **Why does `withAgent()` connect `withAgent` to `NotesPanel.tsx`, `DiscoverPage.tsx`, `QuizPanel.tsx`, `agentStore.ts`, `TutorPanel.tsx`?**
  _High betweenness centrality (0.249) - this node is a cross-community bridge._
- **Are the 38 inferred relationships involving `Lesson` (e.g. with `get_course_friends()` and `get_course_lessons()`) actually correct?**
  _`Lesson` has 38 INFERRED edges - model-reasoned connections that need verification._
- **Should `guest_service.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06398390342052314 - nodes in this community are weakly interconnected._