# Graph Report - Youto  (2026-12-18)

## Corpus Check
- 266 files · ~297,757 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 19 file(s) not represented in the graph (top: (none) 12, .example 4, .ini 1)

## Summary
- 2408 nodes · 5388 edges · 138 communities (118 shown, 20 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 281 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `07ac7e1b`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- AgentDock.tsx
- sqlalchemy
- useAuthStore
- get_accessible_lesson
- test_quiz.py
- with
- schemas/__init__.py
- CoursePage.tsx
- authStore.ts
- llm_service.py
- main.py
- 🚀 Youto — Production Deployment Guide
- App.tsx
- test_auth.py
- react-router-dom
- groups
- test_email_auth.py
- analyze
- test_llm_models.py
- User
- NotesPanel.tsx
- package.json
- test_connection_release.py
- guestDemo.test.tsx
- test_playlists_and_cron.py
- transcript_providers.py
- youtube_service.py
- logger.py
- with
- _used
- test_transcripts.py
- delete_expired_guests
- test_p1_correctness.py
- Project Progress & Changes
- recommend
- RedisUnavailableError
- ensure_transcript
- dependencies
- compilerOptions
- test_packaging.py
- pytest
- test_security_regressions.py
- auth.py
- Lesson
- extract_playlist
- compilerOptions
- test_rate_limit.py
- recording_client
- fixture
- verify_password
- test_google_oauth.py
- FakeClient
- cleanup_expired_guests
- test_consume_refresh_token_uses_atomic_set_nx
- test_guest.py
- TranscriptUnavailable
- create_refresh_token
- RichTextEditor.tsx
- hooks
- timestampParser.tsx
- steps
- import_playlist_into_course
- test_health.py
- get_client
- backend
- RecommendationLevel
- GeminiQuotaError
- index.ts
- get_transcript
- backend
- postgres
- frontend
- networks
- GuidedTour.tsx
- steps
- concurrency
- agentStore.ts
- test_incr_with_ttl
- Progress.md
- YouTube Course Converter - Complete Architecture
- scripts
- jobs
- ready
- websocket_endpoint
- YouTube Course Converter (Youto)
- Code graph (Graphify)
- CLAUDE.md
- courses.py
- concurrency
- image_tag
- get_activity
- get_notifications
- create_access_token
- vercelConfig.test.ts
- providers
- Contributing to Youto
- test_backup_postgres.sh script
- revocation_store
- withAgent
- import_playlist_task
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
- agentGeometry.ts
- _call_groq_model
- services
- depends_on
- healthcheck
- checkpw_calls
- SDLC Setup & Cleanup Roadmap
- test_cors.py
- PLAN.md: audit follow-ups (Dec 2026)
- environment
- on
- tsconfig.json
- backup_postgres.sh
- youto-backend
- Yt-Cr-Frontend.md
- First-visit guided tour
- bug_report.md
- fake_revocation_store
- React + TypeScript + Vite
- feature_request.md
- volumes
- env

## God Nodes (most connected - your core abstractions)
1. `User` - 116 edges
2. `Lesson` - 80 edges
3. `Course` - 74 edges
4. `useAuthStore` - 41 edges
5. `getErrorMessage()` - 39 edges
6. `react` - 37 edges
7. `Project Progress & Changes` - 37 edges
8. `TranscriptUnavailable` - 36 edges
9. `react-router-dom` - 31 edges
10. `Progress` - 28 edges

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

## Communities (138 total, 20 thin omitted)

### Community 0 - "AgentDock.tsx"
Cohesion: 0.19
Nodes (16): AgentDock(), endDrag(), moveHome(), onKeyDown(), onPointerMove(), HIDDEN_ON, measure(), sameRect() (+8 more)

### Community 1 - "sqlalchemy"
Cohesion: 0.06
Nodes (17): downgrade(), upgrade(), upgrade(), upgrade(), downgrade(), upgrade(), upgrade(), upgrade() (+9 more)

### Community 2 - "useAuthStore"
Cohesion: 0.10
Nodes (40): AuthCard(), AuthIcon(), Props, GoogleAuth(), Props, AlertIcon(), CheckIcon(), common (+32 more)

### Community 3 - "get_accessible_lesson"
Cohesion: 0.06
Nodes (18): generate_lesson_quiz(), generate_lesson_summary(), get_course_lessons(), get_lesson(), get_lesson_quiz(), get_lesson_summary(), get_notes(), NotesPayload (+10 more)

### Community 4 - "test_quiz.py"
Cohesion: 0.08
Nodes (26): _generate(), parse_quiz(), Quiz, QuizQuestion, gemini(), _lesson(), _quiz_json(), test_gemini_quota_exhausted_is_friendly_503() (+18 more)

### Community 5 - "with"
Cohesion: 0.05
Nodes (44): if, runs-on, steps, timeout-minutes, concurrency, cancel-in-progress, group, if (+36 more)

### Community 6 - "schemas/__init__.py"
Cohesion: 0.05
Nodes (31): BaseResponse, TimestampMixin, CourseCreate, CourseDetailResponse, CourseResponse, CourseUpdate, LessonResponse, PlaylistExtractRequest (+23 more)

### Community 7 - "CoursePage.tsx"
Cohesion: 0.10
Nodes (26): Loading(), PathGraph(), Props, ProgressBar(), Props, Props, VideoNode(), QuizPanel() (+18 more)

### Community 8 - "authStore.ts"
Cohesion: 0.08
Nodes (33): UploadPage(), handleSubmit(), api, queue, RetriableRequest, retryWith(), Waiter, authService (+25 more)

### Community 9 - "llm_service.py"
Cohesion: 0.13
Nodes (10): generate_summary(), is_ready(), model_chain(), parse_model_entry(), _provider_ready(), test_summaries_are_always_written_in_english(), test_is_ready_false_without_any_key(), test_model_chain_skips_providers_without_a_key_and_unknown_entries() (+2 more)

### Community 10 - "main.py"
Cohesion: 0.11
Nodes (7): get_current_user(), require_cron_secret(), NotificationResponse, get_db(), _get(), get_cached_curriculum(), _sqlite_foreign_keys()

### Community 11 - "🚀 Youto — Production Deployment Guide"
Cohesion: 0.05
Nodes (37): 10. WebSockets in Production, 11. Production Compose File, 12. Pre-Launch Checklist, 13. Monitoring & Maintenance, 14. Rollback Procedure, 15. Transcripts (SerpApi + Supadata), 1. Architecture Overview (Current), 2.1 Services Used (+29 more)

### Community 12 - "App.tsx"
Cohesion: 0.08
Nodes (21): App(), ProtectedRoute(), ErrorBoundary, Props, State, Navbar(), HeatmapProps, LeetcodeHeatmap() (+13 more)

### Community 13 - "test_auth.py"
Cohesion: 0.14
Nodes (16): _b64url(), _claims(), _hand_built_token(), _me(), _signup_and_verify(), test_access_token_authenticates(), test_alg_none_token_rejected(), test_expired_token_rejected() (+8 more)

### Community 14 - "react-router-dom"
Cohesion: 0.12
Nodes (17): react-aria-components@^1.19.0, DatePicker(), CourseCard(), CourseGrid(), Props, DashboardPage(), courseService, IMPORT_FAILED_MESSAGE (+9 more)

### Community 15 - "groups"
Cohesion: 0.06
Nodes (33): patterns, patterns, patterns, patterns, actions, base-images, compose-images, google (+25 more)

### Community 16 - "test_email_auth.py"
Cohesion: 0.06
Nodes (53): create_email_verify_token(), create_password_reset_token(), _branded_email(), _log_link_for_dev(), _redact_email(), send_account_exists_email(), _send_email(), send_overdue_email() (+45 more)

### Community 17 - "analyze"
Cohesion: 0.06
Nodes (31): name, permissions, runs-on, steps, strategy, timeout-minutes, concurrency, cancel-in-progress (+23 more)

### Community 18 - "test_llm_models.py"
Cohesion: 0.16
Nodes (11): call_llm(), generate_course_phases(), _groq_429(), test_default_phase_model_is_not_the_retired_groq_model(), test_empty_answer_moves_to_next_model(), test_every_model_rate_limited_raises_quota_error(), test_model_chains_configurable_from_env(), test_no_configured_model_raises() (+3 more)

### Community 19 - "User"
Cohesion: 0.06
Nodes (32): User, generate_ws_ticket(), authenticate(), create_user_with_stats(), _find_user(), forgot_password(), _frontend_link(), google_sign_in() (+24 more)

### Community 20 - "NotesPanel.tsx"
Cohesion: 0.20
Nodes (8): flushedSaves, LoadState, NotesPanel(), handleGenerateSummary(), Props, SaveStatus, notesService, NOTES_AUTOSAVE_DELAY_MS

### Community 21 - "package.json"
Cohesion: 0.09
Nodes (29): devDependencies, autoprefixer@^10.5.4, jsdom@^29.1.1, oxlint@^1.71.0, postcss@^8.5.19, prettier@^3.10.3, tailwindcss@^3.4.19, @testing-library/jest-dom@^8.0.0 (+21 more)

### Community 22 - "test_connection_release.py"
Cohesion: 0.15
Nodes (22): _assert_released(), _lesson(), _make_guest(), test_extract_task_keeps_description_written_meanwhile(), test_extract_task_releases_connection(), metadata(), test_generate_summary_keeps_fetched_transcript_when_llm_fails(), test_generate_summary_releases_connection() (+14 more)

### Community 23 - "guestDemo.test.tsx"
Cohesion: 0.17
Nodes (18): DemoCallout(), GuestBanner(), HEADLINES, SignupPromptModal(), useEndDemoOnArrival(), useLeaveDemo(), useStartDemo(), start() (+10 more)

### Community 24 - "test_playlists_and_cron.py"
Cohesion: 0.08
Nodes (12): check_overdue(), retry_extractions(), cleanup_stuck_imports(), sent_emails(), _course_at(), cron_secret(), import_env(), test_cleanup_deletes_only_old_processing_imports() (+4 more)

### Community 25 - "transcript_providers.py"
Cohesion: 0.14
Nodes (14): configured_providers(), fetch_from_serpapi(), fetch_from_supadata(), _get(), get_transcript(), _pick_serpapi_alternative(), _serpapi_call(), _serpapi_transcript() (+6 more)

### Community 26 - "youtube_service.py"
Cohesion: 0.15
Nodes (6): _clean_caption_text(), extract_playlist_info(), extract_video_metadata(), extract_video_task(), test_youtube_service_honours_max_videos(), test_extract_playlist_info_caps_entries()

### Community 27 - "logger.py"
Cohesion: 0.05
Nodes (14): add_error_handlers(), _ai_ready(), _build_prompt(), get_recommendation(), get_reddit_sentiment(), search_playlists(), _build_formatter(), get_logger() (+6 more)

### Community 28 - "with"
Cohesion: 0.08
Nodes (24): with, category, command_timeout, context, exit-code, fingerprint, format, host (+16 more)

### Community 29 - "_used"
Cohesion: 0.21
Nodes (11): _lesson_for(), _recommend(), _regular_user(), test_failed_guest_recommendation_is_refunded(), test_failed_guest_summary_is_refunded(), test_guest_gets_one_recommendation_cached_ones_are_free(), test_guest_gets_one_summary(), test_guest_summary_needs_course_access_first() (+3 more)

### Community 30 - "test_transcripts.py"
Cohesion: 0.12
Nodes (18): transcript_obtainable(), retry_incomplete_extractions(), api_keys(), http(), _lesson(), _segments(), task_db(), test_api_no_captions_verdict_is_remembered() (+10 more)

### Community 31 - "delete_expired_guests"
Cohesion: 0.27
Nodes (9): delete_expired_guests(), delete(), _ago(), _guest_user(), _populate(), test_delete_expired_guests_removes_all_their_data_and_nothing_else(), test_delete_expired_guests_uses_ttl_setting(), test_delete_expired_guests_without_guests_is_noop() (+1 more)

### Community 32 - "test_p1_correctness.py"
Cohesion: 0.12
Nodes (4): test_gemini_models_configurable(), test_notes_and_progress_reject_unknown_or_foreign_lessons(), test_watch_time_bounds(), test_websocket_accepts_joined_friend()

### Community 33 - "Project Progress & Changes"
Cohesion: 0.06
Nodes (31): 10. Cron Endpoints: Dedicated Secret in a Header (Dec 2026), 11. Google OAuth: Fail Closed on Token Verification (Dec 2026), 12. Config: Refuse Insecure SECRET_KEY Outside Development (Dec 2026), 14. Security: Rate Limits on Login and Costly Endpoints (Dec 2026), 15. P1 Correctness Sweep (Dec 2026), 16. Ops: Deploy Ships the Compose File (Dec 2026), 17. CI: Stricter, Cheaper Test Workflow (Dec 2026), 18. Ops: Safer Build & Deploy (Dec 2026) (+23 more)

### Community 34 - "recommend"
Cohesion: 0.22
Nodes (5): recommend(), consume_guest_quota(), _limit_detail(), refund_guest_quota(), test_quota_is_noop_for_regular_users()

### Community 35 - "RedisUnavailableError"
Cohesion: 0.14
Nodes (11): incr_with_ttl(), mark_password_reset(), _password_reset_key(), password_reset_marked(), RedisUnavailableError, test_logout_reports_503_when_revocation_store_down(), boom(), test_guest_creation_fails_closed_without_redis() (+3 more)

### Community 36 - "ensure_transcript"
Cohesion: 0.14
Nodes (7): _content_error(), generate_lesson_summary(), generate_summary_for_user(), ensure_transcript(), save_transcript(), backfill_transcripts(), main()

### Community 37 - "dependencies"
Cohesion: 0.12
Nodes (16): dependencies, axios@^1.22.0, @internationalized/date@^3.12.2, react@^19.2.7, react-dom@^19.2.7, @react-oauth/google@^0.13.5, react-router-dom@^7.18.7, @tiptap/pm@^3.35.2 (+8 more)

### Community 38 - "compilerOptions"
Cohesion: 0.10
Nodes (19): compilerOptions, allowArbitraryExtensions, allowImportingTsExtensions, erasableSyntaxOnly, jsx, lib, module, moduleDetection (+11 more)

### Community 39 - "test_packaging.py"
Cohesion: 0.18
Nodes (8): _is_excluded(), _load_baseline(), _patterns(), test_baseline_refuses_unstamped_database(), test_dockerignore_excludes_local_secrets_and_data(), test_dockerignore_keeps_every_migration(), test_dockerignore_keeps_runtime_files(), test_matcher_sanity()

### Community 40 - "pytest"
Cohesion: 0.19
Nodes (8): Settings, test_dev_and_test_allow_placeholder_secret_key(), test_production_accepts_strong_secret_key(), test_production_defaults_refuse_to_start(), test_production_refuses_cron_secret_equal_to_signing_key(), test_production_refuses_default_or_short_secret_key(), test_settings_normalizes_postgres_scheme(), test_settings_parses_allowed_origins_variants()

### Community 41 - "test_security_regressions.py"
Cohesion: 0.21
Nodes (7): _login(), _refresh(), test_password_reset_revokes_refresh_tokens_issued_before(), test_password_reset_revokes_refresh_tokens_without_password_binding(), test_profile_avatar_url_must_be_http(), test_refresh_token_without_password_binding_still_refreshes(), _verified_user()

### Community 42 - "auth.py"
Cohesion: 0.10
Nodes (28): _email_key(), forgot_password(), get_me(), google_oauth(), login(), logout(), refresh_token(), resend_verification() (+20 more)

### Community 43 - "Lesson"
Cohesion: 0.09
Nodes (30): Course, Lesson, Notification, Progress, _already_notified(), check_overdue_courses_task(), _is_completed_by_creator(), _delete_if_still_processing() (+22 more)

### Community 44 - "extract_playlist"
Cohesion: 0.29
Nodes (3): extract_playlist(), get_playlist(), my_uploads()

### Community 45 - "compilerOptions"
Cohesion: 0.12
Nodes (16): compilerOptions, allowImportingTsExtensions, erasableSyntaxOnly, lib, module, moduleDetection, noEmit, noFallthroughCasesInSwitch (+8 more)

### Community 46 - "test_rate_limit.py"
Cohesion: 0.08
Nodes (11): _incr_window(), Limit, test_signup_is_limited_per_email(), counter(), _FakePipeline, _FakeRedis, test_enforce_allows_up_to_limit_then_429(), test_enforce_fails_open_without_redis() (+3 more)

### Community 47 - "recording_client"
Cohesion: 0.25
Nodes (3): recording_client(), recording_session_factory(), sessions()

### Community 48 - "fixture"
Cohesion: 0.13
Nodes (7): auth_client(), client(), override_get_db(), db_session(), memory_password_resets(), memory_rate_limit(), outbox()

### Community 49 - "verify_password"
Cohesion: 0.29
Nodes (6): verify_password(), test_password_helpers_handle_malformed_and_long_inputs(), Engineering & SDLC Suggestions, High Priority — Production Reliability & Security, Low Priority — Governance, Release & DX, Medium Priority — Code Quality, Tooling & Testing

### Community 50 - "test_google_oauth.py"
Cohesion: 0.16
Nodes (15): _client(), GoogleAuthError, GoogleUnavailableError, verify_google_access_token(), _good_tokeninfo(), _install(), _login(), test_audience_mismatch_rejected() (+7 more)

### Community 51 - "FakeClient"
Cohesion: 0.29
Nodes (3): FakeClient, from_url(), fake_from_url()

### Community 52 - "cleanup_expired_guests"
Cohesion: 0.33
Nodes (4): cleanup_expired_guests(), test_cleanup_task_failure_is_logged_not_raised(), test_crashing_guest_recommendation_is_refunded(), boom()

### Community 54 - "test_guest.py"
Cohesion: 0.15
Nodes (16): _extract(), guest(), guest_counter(), _isolated_rate_limits(), rec_stubs(), _start_guest(), summary_stubs(), test_consume_is_single_use_and_refund_restores() (+8 more)

### Community 55 - "TranscriptUnavailable"
Cohesion: 0.14
Nodes (8): get_or_generate_quiz(), _transcript_error(), has_usable_text(), TranscriptUnavailable, none(), quota(), test_serpapi_errors_are_classified(), test_supadata_errors_are_classified()

### Community 56 - "create_refresh_token"
Cohesion: 0.33
Nodes (5): create_refresh_token(), test_logout_revokes_refresh_token(), test_logout_works_without_access_token(), test_refresh_token_is_single_use(), test_refresh_with_non_numeric_subject_is_401()

### Community 57 - "RichTextEditor.tsx"
Cohesion: 0.16
Nodes (11): @tiptap/extension-highlight@^3.35.2, @tiptap/extension-underline@^3.35.2, @tiptap/react@^3.35.2, @tiptap/starter-kit@^3.35.2, MenuBar(), RichTextEditor(), RichTextEditorProps, @tiptap/extension-highlight (+3 more)

### Community 58 - "hooks"
Cohesion: 0.14
Nodes (13): args, entry, exclude, files, id, language, name, pass_filenames (+5 more)

### Community 59 - "timestampParser.tsx"
Cohesion: 0.29
Nodes (9): dompurify@^3.5.1, html-react-parser@^6.1.5, isTextNode(), processTextNode(), renderRichTextWithTimestamps(), seekVideo(), timeToSeconds(), dompurify (+1 more)

### Community 60 - "steps"
Cohesion: 0.05
Nodes (49): runs-on, services, steps, timeout-minutes, env, runs-on, services, steps (+41 more)

### Community 61 - "import_playlist_into_course"
Cohesion: 0.15
Nodes (7): import_playlist_into_course(), _phase_map(), PlaylistImportError, import_stubs(), playlist(), test_playlist_cap_is_applied_even_if_extractor_ignores_it(), _videos()

### Community 62 - "test_health.py"
Cohesion: 0.31
Nodes (7): _alembic_version(), _drop_alembic_version(), test_not_ready_when_db_is_unstamped(), test_not_ready_when_db_unreachable_hides_error(), test_not_ready_when_stamp_table_is_empty(), test_ready_accepts_unknown_revision(), test_ready_when_db_is_stamped()

### Community 63 - "get_client"
Cohesion: 0.21
Nodes (7): _connect(), get_client(), revoke_refresh_token(), test_client_has_bounded_socket_timeouts(), test_connected_client_is_reused(), test_reconnects_after_startup_failure_once_interval_passed(), 13. Auth: Logout Revokes the Refresh Token (Dec 2026)

### Community 64 - "backend"
Cohesion: 0.05
Nodes (49): command, container_name, depends_on, env_file, environment, image, logging, networks (+41 more)

### Community 66 - "GeminiQuotaError"
Cohesion: 0.11
Nodes (11): call_gemini(), GeminiQuotaError, _is_quota_error(), _run_chain(), test_call_gemini_tries_every_model_in_gemini_models(), test_call_gemini_raises_quota_error_when_every_model_is_rate_limited(), AI models per feature, Changing a model (+3 more)

### Community 67 - "index.ts"
Cohesion: 0.13
Nodes (15): LoadState, OPTION_LETTERS, Props, progressService, quizService, NotificationState, useNotificationStore, inFlight (+7 more)

### Community 68 - "get_transcript"
Cohesion: 0.24
Nodes (7): get_transcript(), _Resp, test_every_api_out_of_quota_is_quota(), test_no_captions_from_serpapi_doesnt_spend_supadata_credit(), test_supadata_is_the_backup_when_serpapi_is_out_of_quota(), test_without_api_keys_nothing_is_called(), 23. Transcripts That Work in Production, With Timestamps (2026-12-16)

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
Cohesion: 0.14
Nodes (20): Box, cardPosition(), findTarget(), GuidedTour(), holeClipPath(), paddedBox(), prefersReducedMotion(), ResolvedStep (+12 more)

### Community 74 - "steps"
Cohesion: 0.24
Nodes (11): steps, steps, AWS_HOST, INPUT_TAG, steps, env, id, if (+3 more)

### Community 75 - "concurrency"
Cohesion: 0.67
Nodes (3): concurrency, cancel-in-progress, group

### Community 76 - "agentStore.ts"
Cohesion: 0.16
Nodes (13): useAgentActions(), AGENT_LINGER_MS, AgentAction, AgentLines, AgentMode, AgentState, clearLinger(), useAgentStore (+5 more)

### Community 78 - "Progress.md"
Cohesion: 0.15
Nodes (8): Guest demo: what visitors can do, name, name, permissions, contents, Reporting a Vulnerability, Security Policy, Security & Secret Hygiene Rules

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
Cohesion: 0.13
Nodes (11): Code graph (Graphify), Install (once), Not included, Regenerate (after code changes), Use it, What is committed, 🚀 Deployment Pipeline, 🎯 Key Architecture Decisions (+3 more)

### Community 86 - "CLAUDE.md"
Cohesion: 0.14
Nodes (12): Architecture map, Backend, Backend (`backend/app/`), Code graph (Graphify), Coding rules, Commands (repo root), Definition of done, Frontend (+4 more)

### Community 87 - "courses.py"
Cohesion: 0.14
Nodes (18): CourseShare, create_course(), delete_course(), get_course(), get_course_friends(), join_course(), list_courses(), share_course() (+10 more)

### Community 88 - "concurrency"
Cohesion: 0.67
Nodes (3): concurrency, cancel-in-progress, group

### Community 89 - "image_tag"
Cohesion: 0.25
Nodes (8): description, required, image_tag, on, push, workflow_dispatch, branches, inputs

### Community 90 - "get_activity"
Cohesion: 0.18
Nodes (5): get_activity(), get_profile(), get_stats(), ProfileUpdate, update_profile()

### Community 92 - "create_access_token"
Cohesion: 0.40
Nodes (4): create_access_token(), test_logout_ignores_access_token_in_body(), ws_client(), test_profile_accepts_https_avatar_url()

### Community 93 - "vercelConfig.test.ts"
Cohesion: 0.29
Nodes (5): config, HeaderRule, headers, headers, rewrites

### Community 95 - "Contributing to Youto"
Cohesion: 0.12
Nodes (15): 1. Branching & Workflow, 2. Commit Messages, 3. Local Setup, 4. Before Opening a Pull Request, 5. Database Migrations (Alembic), 6. Pull Request Checklist, Backend, Contributing to Youto (+7 more)

### Community 96 - "test_backup_postgres.sh script"
Cohesion: 0.52
Nodes (6): backup_files(), fail(), new_repo(), pass(), run_backup(), test_backup_postgres.sh script

### Community 98 - "withAgent"
Cohesion: 0.18
Nodes (12): Accessibility, Adding a new AI feature, Code, Look, Not done yet, The AI mascot, What it does, Where it is (+4 more)

### Community 99 - "import_playlist_task"
Cohesion: 0.15
Nodes (6): cache_curriculum(), _set(), extract_videos_paced(), import_playlist_task(), test_import_runs_metadata_paced(), test_paced_runner_waits_between_videos()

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
Cohesion: 0.25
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

### Community 110 - "agentGeometry.ts"
Cohesion: 0.24
Nodes (12): EDGE, GAP, homeToPoint(), Point, PUPIL_MAX, pupilOffset(), Rect, AgentMascot() (+4 more)

### Community 112 - "services"
Cohesion: 0.40
Nodes (4): services, volumes, postgres_data, redis_data

### Community 113 - "depends_on"
Cohesion: 0.40
Nodes (5): depends_on, postgres, redis, condition, condition

### Community 114 - "healthcheck"
Cohesion: 0.40
Nodes (5): interval, retries, test, timeout, healthcheck

### Community 116 - "SDLC Setup & Cleanup Roadmap"
Cohesion: 0.29
Nodes (7): Phase 1: Repository & Folder Cleanup, Phase 2: Documentation & Config Alignment, Phase 3: Code Quality, Linting & Pre-Commit Gates, Phase 4: Testing & Coverage, Phase 5: CI/CD Consolidation & GitHub Governance, Phase 6: Developer Experience (DX), SDLC Setup & Cleanup Roadmap

### Community 118 - "PLAN.md: audit follow-ups (Dec 2026)"
Cohesion: 0.29
Nodes (6): Follow-ups from the Dec 2026 hardening review, P0: Security, P1: Correctness, P2: Pipeline / SDLC, P3: Docs & hygiene, PLAN.md: audit follow-ups (Dec 2026)

### Community 119 - "environment"
Cohesion: 0.50
Nodes (4): environment, APP_ENV, DATABASE_URL, REDIS_URL

### Community 120 - "on"
Cohesion: 0.67
Nodes (3): on, pull_request, workflow_call

### Community 131 - "Yt-Cr-Frontend.md"
Cohesion: 0.33
Nodes (5): 🎨 FRONTEND ARCHITECTURE, Frontend Component Hierarchy, 📊 State Management Flow (Zustand), UI/UX Philosophy, YouTube Course Converter - Frontend Architecture

### Community 132 - "First-visit guided tour"
Cohesion: 0.33
Nodes (6): Adding a step, Behaviour, Code, First-visit guided tour, How it looks, Steps (`frontend/src/components/tour/tourSteps.ts`)

### Community 134 - "bug_report.md"
Cohesion: 0.33
Nodes (5): Describe the Bug, Environment, Expected Behavior, Logs / Screenshots, Steps to Reproduce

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

## Knowledge Gaps
- **1 isolated node(s):** `youto-backend`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 979 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **20 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Project Progress & Changes` connect `Project Progress & Changes` to `GeminiQuotaError`, `withAgent`, `get_transcript`, `schemas/__init__.py`, `Progress.md`, `get_client`?**
  _High betweenness centrality (0.246) - this node is a cross-community bridge._
- **Are the 69 inferred relationships involving `User` (e.g. with `get_current_user()` and `get_me()`) actually correct?**
  _`User` has 69 INFERRED edges - model-reasoned connections that need verification._
- **What connects `youto-backend` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `sqlalchemy` be split into smaller, more focused modules?**
  _Cohesion score 0.05649717514124294 - nodes in this community are weakly interconnected._
- **Why does `withAgent()` connect `withAgent` to `index.ts`, `CoursePage.tsx`, `agentStore.ts`, `App.tsx`, `NotesPanel.tsx`?**
  _High betweenness centrality (0.236) - this node is a cross-community bridge._
- **Are the 31 inferred relationships involving `Lesson` (e.g. with `get_course_friends()` and `get_course_lessons()`) actually correct?**
  _`Lesson` has 31 INFERRED edges - model-reasoned connections that need verification._
- **Should `useAuthStore` be split into smaller, more focused modules?**
  _Cohesion score 0.10286382232612508 - nodes in this community are weakly interconnected._