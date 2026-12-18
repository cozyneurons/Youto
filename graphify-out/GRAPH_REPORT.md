# Graph Report - Youto  (2026-12-18)

## Corpus Check
- 282 files · ~321,492 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 19 file(s) not represented in the graph (top: (none) 12, .example 4, .ini 1)

## Summary
- 2540 nodes · 5628 edges · 158 communities (131 shown, 27 thin omitted)
- Extraction: 97% EXTRACTED · 3% INFERRED · 0% AMBIGUOUS · INFERRED: 184 edges (avg confidence: 0.91)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `d42e55d9`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- AgentDock.tsx
- guest_service.py
- getErrorMessage
- lessons.py
- test_quiz.py
- with
- canonical_youtube_url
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
- email_service.py
- User
- package.json
- Lesson
- guestDemo.test.tsx
- Course
- transcript_providers.py
- youtube_service.py
- pydantic
- with
- fixture
- test_transcripts.py
- delete_expired_guests
- test_p1_correctness.py
- Project Progress & Changes
- recommend
- get_client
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
- hash_password
- test_google_oauth.py
- tutor_service.py
- auth.py
- _verified_user
- test_guest.py
- TranscriptUnavailable
- test_tutor.py
- RichTextEditor.tsx
- hooks
- TutorPanel.tsx
- steps
- import_playlist_into_course
- test_health.py
- test_auth_hardening.py
- backend
- _answer_text
- call_gemini
- index.ts
- get_transcript
- backend
- postgres
- frontend
- networks
- get_or_generate_quiz
- steps
- test_recommendations.py
- RedisUnavailableError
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
- ProfileUpdate
- Passage
- get_logger
- vercelConfig.test.ts
- parse_quiz
- Contributing to Youto
- test.yml
- schemas/__init__.py
- The AI mascot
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
- test_playlist_url.py
- transcript_api
- services
- depends_on
- healthcheck
- google_oauth_service.py
- SDLC Setup & Cleanup Roadmap
- test_cors.py
- google_oauth
- environment
- extract_video_id_from_url
- ask
- tsconfig.json
- backup_postgres.sh
- youto-backend
- format_timestamp
- _start_guest
- RecommendationLevel
- bug_report.md
- as_user
- account_service.py
- fake_revocation_store
- React + TypeScript + Vite
- feature_request.md
- generate_lesson_summary
- Yt-Cr-Frontend.md
- error_handler.py
- GoogleProfile
- timed_passages
- get_notifications
- _FakeYDL
- AI tutor: "Ask about this video"
- vitest
- question_moment
- get_me
- Limit
- counter
- _FakePipeline
- revocation_store
- PULL_REQUEST_TEMPLATE.md
- volumes
- Security Policy

## God Nodes (most connected - your core abstractions)
1. `User` - 77 edges
2. `Course` - 70 edges
3. `Lesson` - 62 edges
4. `useAuthStore` - 41 edges
5. `Project Progress & Changes` - 39 edges
6. `getErrorMessage()` - 39 edges
7. `react` - 37 edges
8. `TranscriptUnavailable` - 31 edges
9. `react-router-dom` - 31 edges
10. `Progress` - 27 edges

## Surprising Connections (you probably didn't know these)
- `Why this split` --references--> `_answer_text()`  [INFERRED]
  docs/architecture/AI_MODELS.md → backend/app/services/llm_service.py
- `8. Auth: Enforce Access-Token Type on Protected Routes (Dec 2026)` --references--> `get_current_user()`  [INFERRED]
  docs/Progress.md → backend/app/middleware/auth_middleware.py
- `22. Email/Password Auth with Verification + Guest Demo (2026-12-16)` --references--> `UserResponse`  [INFERRED]
  docs/Progress.md → backend/app/schemas/user.py
- `If we adopt it` --references--> `Settings`  [INFERRED]
  docs/research/MONID_TRANSCRIPTS.md → backend/app/config.py
- `P0: Security` --references--> `get_current_user()`  [INFERRED]
  PLAN.md → backend/app/middleware/auth_middleware.py

## Import Cycles
- 2-file cycle: `backend/app/services/transcript_providers.py -> backend/app/services/youtube_service.py -> backend/app/services/transcript_providers.py`

## Communities (158 total, 27 thin omitted)

### Community 0 - "AgentDock.tsx"
Cohesion: 0.06
Nodes (58): What it does, AgentDock(), endDrag(), moveHome(), onKeyDown(), onPointerMove(), HIDDEN_ON, measure() (+50 more)

### Community 1 - "guest_service.py"
Cohesion: 0.07
Nodes (11): downgrade(), upgrade(), upgrade(), upgrade(), downgrade(), upgrade(), upgrade(), upgrade() (+3 more)

### Community 2 - "getErrorMessage"
Cohesion: 0.10
Nodes (38): AuthCard(), AuthIcon(), Props, GoogleAuth(), Props, AlertIcon(), CheckIcon(), common (+30 more)

### Community 3 - "lessons.py"
Cohesion: 0.06
Nodes (20): ask_tutor(), clear_tutor_chat(), generate_lesson_quiz(), generate_lesson_summary(), get_course_lessons(), get_lesson(), get_lesson_quiz(), get_lesson_summary() (+12 more)

### Community 4 - "test_quiz.py"
Cohesion: 0.08
Nodes (26): _generate(), parse_quiz(), Quiz, QuizQuestion, gemini(), _lesson(), _quiz_json(), test_gemini_quota_exhausted_is_friendly_503() (+18 more)

### Community 5 - "with"
Cohesion: 0.05
Nodes (44): if, runs-on, steps, timeout-minutes, concurrency, cancel-in-progress, group, if (+36 more)

### Community 6 - "canonical_youtube_url"
Cohesion: 0.20
Nodes (4): PlaylistExtractRequest, canonical_youtube_url(), test_invalid_url(), test_valid_youtube_playlist_url()

### Community 7 - "NotesPanel.tsx"
Cohesion: 0.15
Nodes (16): Loading(), Props, VideoNode(), QuizPanel(), generate(), generateButton(), startRun(), Props (+8 more)

### Community 8 - "authStore.ts"
Cohesion: 0.10
Nodes (22): HeatmapProps, LeetcodeHeatmap(), ProfilePage(), api, queue, RetriableRequest, retryWith(), Waiter (+14 more)

### Community 9 - "DiscoverPage.tsx"
Cohesion: 0.13
Nodes (11): generate_summary(), is_ready(), model_chain(), parse_model_entry(), _provider_ready(), test_summaries_are_always_written_in_english(), test_is_ready_false_without_any_key(), test_model_chain_skips_providers_without_a_key_and_unknown_entries() (+3 more)

### Community 10 - "main.py"
Cohesion: 0.13
Nodes (12): get_current_user(), Base, UserStats, User, get_user_stats(), get_activity(), get_profile(), get_stats() (+4 more)

### Community 11 - "🚀 Youto — Production Deployment Guide"
Cohesion: 0.05
Nodes (37): 10. WebSockets in Production, 11. Production Compose File, 12. Pre-Launch Checklist, 13. Monitoring & Maintenance, 14. Rollback Procedure, 15. Transcripts (SerpApi + Supadata), 1. Architecture Overview (Current), 2.1 Services Used (+29 more)

### Community 12 - "test_tutor.py"
Cohesion: 0.10
Nodes (20): App(), ProtectedRoute(), ErrorBoundary, Props, State, Navbar(), DiscoverPage(), handleImport() (+12 more)

### Community 13 - "test_auth.py"
Cohesion: 0.08
Nodes (28): create_access_token(), create_refresh_token(), verify_token(), _b64url(), _claims(), _hand_built_token(), _me(), _signup_and_verify() (+20 more)

### Community 14 - "CoursePage.tsx"
Cohesion: 0.09
Nodes (26): react-aria-components@^1.19.0, DatePicker(), PathGraph(), Props, ProgressBar(), Props, CourseCard(), CourseGrid() (+18 more)

### Community 15 - "groups"
Cohesion: 0.06
Nodes (33): patterns, patterns, patterns, patterns, actions, base-images, compose-images, google (+25 more)

### Community 16 - "test_email_auth.py"
Cohesion: 0.19
Nodes (25): token_from_link(), _last_link(), _login(), _me(), _signup(), test_google_into_verified_account_keeps_password(), test_google_signup_is_verified(), test_google_takes_over_unverified_account_and_kills_attacker_password() (+17 more)

### Community 17 - "analyze"
Cohesion: 0.06
Nodes (31): name, permissions, runs-on, steps, strategy, timeout-minutes, concurrency, cancel-in-progress (+23 more)

### Community 18 - "tutor_service.py"
Cohesion: 0.12
Nodes (15): call_llm(), generate_course_phases(), _answer(), _groq_429(), test_default_phase_model_is_not_the_retired_groq_model(), test_empty_answer_moves_to_next_model(), test_every_model_rate_limited_raises_quota_error(), test_gemini_answer_of_only_thinking_is_empty_so_the_next_model_is_tried() (+7 more)

### Community 19 - "email_service.py"
Cohesion: 0.08
Nodes (26): authenticate(), create_user_with_stats(), _find_user(), forgot_password(), _frontend_link(), google_sign_in(), _queue_verification_email(), resend_verification() (+18 more)

### Community 20 - "User"
Cohesion: 0.15
Nodes (12): 29. The AI Mascot (2026-12-17), flushedSaves, LoadState, NotesPanel(), handleGenerateSummary(), Props, SaveStatus, handleSearch() (+4 more)

### Community 21 - "package.json"
Cohesion: 0.09
Nodes (29): devDependencies, autoprefixer@^10.5.4, jsdom@^29.1.1, oxlint@^1.71.0, postcss@^8.5.19, prettier@^3.10.3, tailwindcss@^3.4.19, @testing-library/jest-dom@^8.0.0 (+21 more)

### Community 22 - "Lesson"
Cohesion: 0.15
Nodes (22): _assert_released(), _lesson(), _make_guest(), test_extract_task_keeps_description_written_meanwhile(), test_extract_task_releases_connection(), metadata(), test_generate_summary_keeps_fetched_transcript_when_llm_fails(), test_generate_summary_releases_connection() (+14 more)

### Community 23 - "guestDemo.test.tsx"
Cohesion: 0.17
Nodes (18): DemoCallout(), GuestBanner(), HEADLINES, SignupPromptModal(), useEndDemoOnArrival(), useLeaveDemo(), useStartDemo(), start() (+10 more)

### Community 24 - "Course"
Cohesion: 0.08
Nodes (12): check_overdue(), retry_extractions(), cleanup_stuck_imports(), sent_emails(), _course_at(), cron_secret(), import_env(), test_cleanup_deletes_only_old_processing_imports() (+4 more)

### Community 25 - "transcript_providers.py"
Cohesion: 0.13
Nodes (15): configured_providers(), fetch_from_serpapi(), fetch_from_supadata(), _get(), get_transcript(), _pick_serpapi_alternative(), _serpapi_call(), _serpapi_transcript() (+7 more)

### Community 26 - "youtube_service.py"
Cohesion: 0.25
Nodes (4): extract_playlist_info(), extract_video_metadata(), test_youtube_service_honours_max_videos(), test_extract_playlist_info_caps_entries()

### Community 27 - "pydantic"
Cohesion: 0.11
Nodes (12): CourseCreate, CourseDetailResponse, CourseResponse, CourseUpdate, CourseShareResponse, FriendProgress, LessonResponse, NotificationResponse (+4 more)

### Community 28 - "with"
Cohesion: 0.08
Nodes (24): with, category, command_timeout, context, exit-code, fingerprint, format, host (+16 more)

### Community 29 - "fixture"
Cohesion: 0.22
Nodes (5): guest_counter(), import_stubs(), playlist(), _isolated_rate_limits(), rec_stubs()

### Community 30 - "test_transcripts.py"
Cohesion: 0.12
Nodes (17): extract_video_task(), extract_videos_paced(), retry_incomplete_extractions(), api_keys(), http(), _lesson(), _segments(), task_db() (+9 more)

### Community 31 - "delete_expired_guests"
Cohesion: 0.25
Nodes (4): delete_expired_guests(), cleanup_expired_guests(), test_cleanup_task_failure_is_logged_not_raised(), boom()

### Community 32 - "test_p1_correctness.py"
Cohesion: 0.12
Nodes (4): test_gemini_models_configurable(), test_notes_and_progress_reject_unknown_or_foreign_lessons(), test_watch_time_bounds(), test_websocket_accepts_joined_friend()

### Community 33 - "Project Progress & Changes"
Cohesion: 0.07
Nodes (30): 10. Cron Endpoints: Dedicated Secret in a Header (Dec 2026), 11. Google OAuth: Fail Closed on Token Verification (Dec 2026), 12. Config: Refuse Insecure SECRET_KEY Outside Development (Dec 2026), 14. Security: Rate Limits on Login and Costly Endpoints (Dec 2026), 15. P1 Correctness Sweep (Dec 2026), 16. Ops: Deploy Ships the Compose File (Dec 2026), 17. CI: Stricter, Cheaper Test Workflow (Dec 2026), 18. Ops: Safer Build & Deploy (Dec 2026) (+22 more)

### Community 34 - "recommend"
Cohesion: 0.15
Nodes (8): recommend(), consume_guest_quota(), _limit_detail(), refund_guest_quota(), cache_curriculum(), _set(), import_playlist_task(), test_consume_is_single_use_and_refund_restores()

### Community 35 - "get_client"
Cohesion: 0.10
Nodes (13): _incr_window(), _connect(), _get(), get_cached_curriculum(), get_client(), revoke_refresh_token(), FakeClient, from_url() (+5 more)

### Community 36 - "ensure_transcript"
Cohesion: 0.14
Nodes (8): ensure_transcript(), known_to_have_no_transcript(), save_transcript(), transcript_obtainable(), backfill_transcripts(), lessons_without_transcript(), main(), 25. Transcripts from Free APIs, Fetched on Demand; Cookies Removed (2026-12-17)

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
Cohesion: 0.22
Nodes (6): _login(), _refresh(), test_password_reset_revokes_refresh_tokens_issued_before(), test_password_reset_revokes_refresh_tokens_without_password_binding(), test_profile_avatar_url_must_be_http(), _verified_user()

### Community 42 - "enforce"
Cohesion: 0.13
Nodes (12): _email_key(), forgot_password(), login(), logout(), resend_verification(), reset_password(), signup(), start_guest() (+4 more)

### Community 43 - "Progress"
Cohesion: 0.09
Nodes (32): Course, Lesson, Notification, Progress, _already_notified(), check_overdue_courses_task(), _is_completed_by_creator(), _delete_if_still_processing() (+24 more)

### Community 44 - "QuizPanel.tsx"
Cohesion: 0.31
Nodes (3): extract_playlist(), get_playlist(), my_uploads()

### Community 45 - "compilerOptions"
Cohesion: 0.12
Nodes (16): compilerOptions, allowImportingTsExtensions, erasableSyntaxOnly, lib, module, moduleDetection, noEmit, noFallthroughCasesInSwitch (+8 more)

### Community 46 - "test_rate_limit.py"
Cohesion: 0.18
Nodes (3): _FakeRedis, test_incr_window_fails_open_on_redis_error(), test_incr_window_uses_redis_pipeline()

### Community 47 - "logger.py"
Cohesion: 0.25
Nodes (3): recording_client(), recording_session_factory(), sessions()

### Community 48 - "fixture"
Cohesion: 0.12
Nodes (8): auth_client(), client(), override_get_db(), db_session(), memory_password_resets(), memory_rate_limit(), outbox(), reset_db()

### Community 49 - "hash_password"
Cohesion: 0.16
Nodes (10): hash_password(), verify_login_password(), verify_password(), test_login_still_accepts_existing_short_password(), test_login_wrong_password_runs_bcrypt_once(), test_password_helpers_handle_malformed_and_long_inputs(), Engineering & SDLC Suggestions, High Priority — Production Reliability & Security (+2 more)

### Community 50 - "test_google_oauth.py"
Cohesion: 0.31
Nodes (11): _good_tokeninfo(), _install(), _login(), test_audience_mismatch_rejected(), test_missing_client_id_returns_503(), test_tokeninfo_client_error_rejected(), test_tokeninfo_network_error_fails_closed(), test_tokeninfo_server_error_fails_closed() (+3 more)

### Community 51 - "tutor_service.py"
Cohesion: 0.08
Nodes (6): TranscriptSegment, _ai_ready(), _build_prompt(), get_recommendation(), get_reddit_sentiment(), search_playlists()

### Community 52 - "auth.py"
Cohesion: 0.26
Nodes (14): refresh_token(), EmailRequest, GoogleOAuthRequest, LogoutRequest, MessageResponse, RefreshRequest, RefreshTokenResponse, ResetPasswordRequest (+6 more)

### Community 53 - "_verified_user"
Cohesion: 0.19
Nodes (12): _create_account_link_token(), create_email_verify_token(), create_password_reset_token(), password_fingerprint(), test_account_link_tokens_cannot_authenticate(), test_forgot_password_does_not_reveal_accounts(), test_reset_password_link_dies_after_password_change(), test_reset_password_rejects_other_token_types() (+4 more)

### Community 54 - "test_guest.py"
Cohesion: 0.15
Nodes (24): _ago(), _extract(), _guest_user(), _lesson_for(), _recommend(), _regular_user(), test_crashing_guest_recommendation_is_refunded(), test_delete_expired_guests_uses_ttl_setting() (+16 more)

### Community 55 - "TranscriptUnavailable"
Cohesion: 0.23
Nodes (7): _transcript_error(), TranscriptUnavailable, test_api_no_captions_verdict_is_remembered(), none(), test_backfill_stops_when_quota_runs_out(), quota(), quota()

### Community 56 - "test_tutor.py"
Cohesion: 0.18
Nodes (21): _lesson(), test_a_time_typed_in_the_question_is_the_moment(), test_ask_answers_from_the_timestamped_transcript_and_saves_the_chat(), test_attached_moment_is_saved_and_given_to_the_tutor(), test_clear_chat_deletes_only_this_users_chat(), test_deleting_a_course_deletes_its_tutor_chats(), test_empty_chat(), test_expired_guest_cleanup_deletes_tutor_chats() (+13 more)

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
Cohesion: 0.22
Nodes (3): import_playlist_into_course(), _phase_map(), PlaylistImportError

### Community 62 - "test_health.py"
Cohesion: 0.31
Nodes (7): _alembic_version(), _drop_alembic_version(), test_not_ready_when_db_is_unstamped(), test_not_ready_when_db_unreachable_hides_error(), test_not_ready_when_stamp_table_is_empty(), test_ready_accepts_unknown_revision(), test_ready_when_db_is_stamped()

### Community 64 - "backend"
Cohesion: 0.05
Nodes (49): command, container_name, depends_on, env_file, environment, image, logging, networks (+41 more)

### Community 65 - "_answer_text"
Cohesion: 0.22
Nodes (6): _answer_text(), _call_gemini_model(), _is_thought(), test_gemini_answer_without_thinking_is_unchanged(), test_gemini_thinking_parts_are_dropped_from_the_answer(), _wire_response()

### Community 66 - "call_gemini"
Cohesion: 0.11
Nodes (11): call_gemini(), GeminiQuotaError, _is_quota_error(), _run_chain(), test_call_gemini_tries_every_model_in_gemini_models(), test_call_gemini_raises_quota_error_when_every_model_is_rate_limited(), AI models per feature, Changing a model (+3 more)

### Community 67 - "index.ts"
Cohesion: 0.13
Nodes (15): LoadState, OPTION_LETTERS, Props, progressService, quizService, NotificationState, useNotificationStore, inFlight (+7 more)

### Community 68 - "get_transcript"
Cohesion: 0.15
Nodes (11): get_transcript(), _Resp, test_every_api_out_of_quota_is_quota(), test_no_captions_from_serpapi_doesnt_spend_supadata_credit(), test_serpapi_errors_are_classified(), test_serpapi_falls_back_to_the_best_available_track(), test_serpapi_returns_timestamped_segments(), test_supadata_errors_are_classified() (+3 more)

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

### Community 73 - "get_or_generate_quiz"
Cohesion: 0.25
Nodes (3): get_or_generate_quiz(), quiz_possible(), has_usable_text()

### Community 74 - "steps"
Cohesion: 0.24
Nodes (11): steps, steps, AWS_HOST, INPUT_TAG, steps, env, id, if (+3 more)

### Community 75 - "test_recommendations.py"
Cohesion: 0.13
Nodes (3): no_cache(), test_gemini_failure_is_generic_and_not_cached(), upstream()

### Community 76 - "RedisUnavailableError"
Cohesion: 0.25
Nodes (7): RedisUnavailableError, test_logout_reports_503_when_revocation_store_down(), boom(), test_guest_creation_fails_closed_without_redis(), down(), test_password_reset_fails_closed_without_redis(), unavailable()

### Community 78 - "Progress.md"
Cohesion: 0.21
Nodes (5): Guest demo: what visitors can do, env, IMAGE_NAME, REGISTRY, name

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

### Community 87 - "CourseShare"
Cohesion: 0.14
Nodes (16): CourseShare, create_course(), delete_course(), get_course(), get_course_friends(), join_course(), list_courses(), share_course() (+8 more)

### Community 88 - "get_course_progress"
Cohesion: 0.67
Nodes (3): concurrency, cancel-in-progress, group

### Community 89 - "image_tag"
Cohesion: 0.25
Nodes (8): description, required, image_tag, on, push, workflow_dispatch, branches, inputs

### Community 91 - "Passage"
Cohesion: 0.20
Nodes (9): Passage, render_context(), select_passages(), _terms(), text_passages(), _long_video(), test_long_transcripts_keep_the_moment_and_the_matching_passages(), test_long_transcripts_without_clues_are_spread_over_the_video() (+1 more)

### Community 92 - "get_logger"
Cohesion: 0.24
Nodes (5): _build_formatter(), get_logger(), JsonFormatter, test_default_text_logger_formatter(), test_json_logger_formatter()

### Community 93 - "vercelConfig.test.ts"
Cohesion: 0.29
Nodes (5): config, HeaderRule, headers, headers, rewrites

### Community 95 - "Contributing to Youto"
Cohesion: 0.18
Nodes (11): 1. Branching & Workflow, 2. Commit Messages, 3. Local Setup, 4. Before Opening a Pull Request, 5. Database Migrations (Alembic), 6. Pull Request Checklist, Backend, Contributing to Youto (+3 more)

### Community 96 - "test.yml"
Cohesion: 0.15
Nodes (15): concurrency, cancel-in-progress, group, name, on, pull_request, workflow_call, permissions (+7 more)

### Community 97 - "schemas/__init__.py"
Cohesion: 0.32
Nodes (7): BaseResponse, TimestampMixin, CourseProgressResponse, ProgressResponse, ProgressUpdate, WatchTimeUpdate, 33. Security Hardening: Sessions, One-Time Links, Input Bounds (2026-12-18)

### Community 98 - "The AI mascot"
Cohesion: 0.13
Nodes (13): Accessibility, Adding a new AI feature, Code, Look, Not done yet, The AI mascot, Where it is, Adding a step (+5 more)

### Community 100 - "Postgres backups"
Cohesion: 0.22
Nodes (9): 1. Pick a provider and create a bucket, 2. Set it up on the host, Optional: encrypted off-site copy (free tier), Postgres backups, Restore, Restore drill (do it once, then every few months), Settings: `/home/ubuntu/youto/.env.backup`, Tests (+1 more)

### Community 101 - "Feature ideas"
Cohesion: 0.20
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

### Community 110 - "test_playlist_url.py"
Cohesion: 0.31
Nodes (5): scheduled(), test_canonical_accepts(), test_canonical_rejects(), test_extract_rejects_non_youtube_urls(), test_extract_stores_canonical_url()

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

### Community 118 - "google_oauth"
Cohesion: 0.12
Nodes (12): google_oauth(), refresh_token_allowed(), mark_password_reset(), _password_reset_key(), password_reset_marked(), Follow-ups from the Dec 2026 hardening review, P0: Security, P1: Correctness (+4 more)

### Community 119 - "environment"
Cohesion: 0.50
Nodes (4): environment, APP_ENV, DATABASE_URL, REDIS_URL

### Community 120 - "extract_video_id_from_url"
Cohesion: 0.36
Nodes (5): extract_video_id_from_url(), test_extract_video_id_missing(), test_extract_video_id_short(), test_extract_video_id_standard(), 35. Cleanup: Dead Code and Unused Dependencies (2026-12-18)

### Community 121 - "ask"
Cohesion: 0.24
Nodes (7): ask(), build_prompt(), clear_thread(), get_thread(), _load_source(), _recent_history(), _Source

### Community 131 - "format_timestamp"
Cohesion: 0.20
Nodes (6): clean_answer(), fix(), format_timestamp(), _match_seconds(), test_clean_answer_normalises_citations_and_drops_impossible_ones(), test_format_timestamp()

### Community 132 - "_start_guest"
Cohesion: 0.25
Nodes (7): guest(), _start_guest(), test_each_guest_is_a_new_account(), test_guest_cannot_log_in_with_password(), test_guest_creation(), test_guest_daily_cap(), test_guest_refresh_works()

### Community 134 - "bug_report.md"
Cohesion: 0.33
Nodes (5): Describe the Bug, Environment, Expected Behavior, Logs / Screenshots, Steps to Reproduce

### Community 135 - "as_user"
Cohesion: 0.22
Nodes (4): as_user(), make(), _client_for(), gemini()

### Community 136 - "account_service.py"
Cohesion: 0.09
Nodes (10): require_cron_secret(), generate_ws_ticket(), random_password_hash(), create_ws_ticket(), password_fingerprint_matches(), refresh_token_matches_password(), verify_account_link_token(), create_guest() (+2 more)

### Community 138 - "React + TypeScript + Vite"
Cohesion: 0.50
Nodes (3): Expanding the Oxlint configuration, React Compiler, React + TypeScript + Vite

### Community 139 - "feature_request.md"
Cohesion: 0.50
Nodes (3): Motivation / Problem Solved, Proposed Design / Acceptance Criteria, Summary

### Community 140 - "generate_lesson_summary"
Cohesion: 0.32
Nodes (3): _content_error(), generate_lesson_summary(), generate_summary_for_user()

### Community 141 - "Yt-Cr-Frontend.md"
Cohesion: 0.33
Nodes (5): 🎨 FRONTEND ARCHITECTURE, Frontend Component Hierarchy, 📊 State Management Flow (Zustand), UI/UX Philosophy, YouTube Course Converter - Frontend Architecture

### Community 143 - "GoogleProfile"
Cohesion: 0.33
Nodes (5): GoogleProfile, captured_emails(), google_login(), login(), _isolated_rate_limits()

### Community 147 - "AI tutor: "Ask about this video""
Cohesion: 0.22
Nodes (8): extract_answer(), AI tutor: "Ask about this video", How a learner uses it, How it works, Not built yet (ideas), Rules, Where the code is, 38. AI Tutor: Hide the Model's Thinking (2026-12-18)

### Community 148 - "vitest"
Cohesion: 0.11
Nodes (19): LEVELS, TOPIC_SUGGESTIONS, UploadPage(), handleSubmit(), Recommendation, recommendationService, IMPORT_FAILED_MESSAGE, IMPORT_POLL_INTERVAL_MS (+11 more)

### Community 149 - "question_moment"
Cohesion: 0.33
Nodes (4): question_moment(), test_extract_answer_keeps_only_the_reply(), test_invalid_questions_are_422(), test_question_moment()

### Community 151 - "Limit"
Cohesion: 0.40
Nodes (4): Limit, test_signup_is_limited_per_email(), test_enforce_allows_up_to_limit_then_429(), test_enforce_fails_open_without_redis()

### Community 155 - "PULL_REQUEST_TEMPLATE.md"
Cohesion: 0.40
Nodes (4): Related Issue / Docs, Summary, Type of Change, Verification Checklist

### Community 156 - "volumes"
Cohesion: 0.67
Nodes (3): volumes, postgres_data, redis_data

### Community 157 - "Security Policy"
Cohesion: 0.67
Nodes (3): Reporting a Vulnerability, Security Policy, Security & Secret Hygiene Rules

## Knowledge Gaps
- **1 isolated node(s):** `youto-backend`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1021 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **27 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Project Progress & Changes` connect `Project Progress & Changes` to `schemas/__init__.py`, `call_gemini`, `get_client`, `get_transcript`, `ensure_transcript`, `Progress.md`, `tutor_service.py`, `AI tutor: "Ask about this video"`, `User`, `extract_video_id_from_url`?**
  _High betweenness centrality (0.298) - this node is a cross-community bridge._
- **Are the 27 inferred relationships involving `User` (e.g. with `get_current_user()` and `create_course()`) actually correct?**
  _`User` has 27 INFERRED edges - model-reasoned connections that need verification._
- **What connects `youto-backend` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `AgentDock.tsx` be split into smaller, more focused modules?**
  _Cohesion score 0.05741626794258373 - nodes in this community are weakly interconnected._
- **Why does `withAgent()` connect `User` to `AgentDock.tsx`, `The AI mascot`, `index.ts`, `NotesPanel.tsx`, `vitest`?**
  _High betweenness centrality (0.285) - this node is a cross-community bridge._
- **Are the 17 inferred relationships involving `Course` (e.g. with `delete_course()` and `list_courses()`) actually correct?**
  _`Course` has 17 INFERRED edges - model-reasoned connections that need verification._
- **Should `guest_service.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06970128022759602 - nodes in this community are weakly interconnected._