# Graph Report - Youto  (2026-12-17)

## Corpus Check
- 246 files · ~109,011 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 19 file(s) not represented in the graph (top: (none) 12, .example 4, .ini 1)

## Summary
- 2120 nodes · 4999 edges · 131 communities (109 shown, 22 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 251 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `250128d0`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- AgentDock.tsx
- guest_service.py
- useAuthStore
- User
- test_quiz.py
- with
- test_youtube_service.py
- CoursePage.tsx
- types/index.ts
- services/api.ts
- main.py
- courses.py
- App.tsx
- test_auth.py
- react
- groups
- test_email_auth.py
- analyze
- Lesson
- account_service.py
- schemas/__init__.py
- package.json
- test_connection_release.py
- guestDemo.test.tsx
- test_playlists_and_cron.py
- transcript_providers.py
- youtube_service.py
- config.py
- with
- auth_service.py
- test_transcripts.py
- email_service.py
- test_p1_correctness.py
- NotesPanel.tsx
- summary_service.py
- redis_service.py
- transcript_service.py
- dependencies
- compilerOptions
- test_packaging.py
- pytest
- issue_tokens
- auth.py
- test_course_access.py
- QuizPanel.tsx
- compilerOptions
- test_rate_limit.py
- logger.py
- fixture
- test_auth_hardening.py
- test_google_oauth.py
- test_recommendations.py
- test_check_overdue.py
- refresh_token
- test_guest.py
- TranscriptUnavailable
- _incr_window
- RichTextEditor.tsx
- hooks
- timestampParser.tsx
- backend-image
- import_playlist_into_course
- test_health.py
- test_redis_service.py
- backend
- recommend
- google_oauth_service.py
- s3_service.py
- _Resp
- backend
- postgres
- frontend
- docker-compose.prod.yml
- postgres
- steps
- test.yml
- steps
- google_oauth
- hash_password
- _recommend
- scripts
- jobs
- ready
- websocket_endpoint
- recording_client
- fixture
- _used
- options
- build-and-deploy.yml
- image_tag
- backend-checks
- error_handler.py
- GoogleProfile
- vercelConfig.test.ts
- env
- jobs
- test_backup_postgres.sh script
- test_smtp_connection_uses_timeout
- test_incr_with_ttl
- test_import_runs_metadata_paced
- healthcheck
- redis
- redis
- .oxlintrc.json
- main.tsx
- @vitejs/plugin-react
- build
- permissions
- deploy
- get_notifications
- _ago
- test_playlist_cap_is_applied_even_if_extractor_ignores_it
- services
- depends_on
- healthcheck
- depends_on
- with
- test_cors.py
- import_env
- environment
- get_me
- Waiter
- tsconfig.json
- backup_postgres.sh
- youto-backend

## God Nodes (most connected - your core abstractions)
1. `User` - 113 edges
2. `Lesson` - 78 edges
3. `Course` - 72 edges
4. `useAuthStore` - 44 edges
5. `getErrorMessage()` - 39 edges
6. `react` - 39 edges
7. `TranscriptUnavailable` - 36 edges
8. `react-router-dom` - 31 edges
9. `Progress` - 28 edges
10. `Navbar()` - 27 edges

## Surprising Connections (you probably didn't know these)
- `test_stranger_cannot_mint_share_link()` --uses--> `CourseShare`  [INFERRED]
  backend/tests/test_course_access.py → backend/app/models/course_share.py
- `test_owner_can_read_own_course()` --uses--> `User`  [INFERRED]
  backend/tests/test_course_access.py → backend/app/models/user.py
- `Props` --references--> `Lesson`  [EXTRACTED]
  frontend/src/components/course/VideoNode.tsx → frontend/src/types/course.ts
- `reset_db()` --uses--> `Base`  [INFERRED]
  backend/tests/conftest.py → backend/app/models/base.py
- `get_course_friends()` --uses--> `CourseShare`  [INFERRED]
  backend/app/routes/courses.py → backend/app/models/course_share.py

## Import Cycles
- 2-file cycle: `backend/app/services/transcript_providers.py -> backend/app/services/youtube_service.py -> backend/app/services/transcript_providers.py`

## Communities (131 total, 22 thin omitted)

### Community 0 - "AgentDock.tsx"
Cohesion: 0.06
Nodes (59): AgentDock(), endDrag(), moveHome(), onKeyDown(), onPointerMove(), HIDDEN_ON, measure(), sameRect() (+51 more)

### Community 1 - "guest_service.py"
Cohesion: 0.09
Nodes (17): downgrade(), upgrade(), downgrade(), upgrade(), upgrade(), Base, CourseShare, Notification (+9 more)

### Community 2 - "useAuthStore"
Cohesion: 0.11
Nodes (36): AuthCard(), AuthIcon(), Props, GoogleAuth(), Props, AlertIcon(), CheckIcon(), common (+28 more)

### Community 3 - "User"
Cohesion: 0.07
Nodes (25): User, get_course(), generate_lesson_summary(), get_course_lessons(), get_lesson(), get_lesson_quiz(), get_lesson_summary(), get_notes() (+17 more)

### Community 4 - "test_quiz.py"
Cohesion: 0.07
Nodes (28): GeminiQuotaError, _generate(), parse_quiz(), Quiz, QuizQuestion, gemini(), _lesson(), _quiz_json() (+20 more)

### Community 5 - "with"
Cohesion: 0.05
Nodes (44): if, runs-on, steps, timeout-minutes, concurrency, cancel-in-progress, group, if (+36 more)

### Community 6 - "test_youtube_service.py"
Cohesion: 0.07
Nodes (21): build_thumbnail_url(), chunk_list(), extract_video_id(), format_duration(), canonical_youtube_url(), is_strong_password(), is_valid_email(), scheduled() (+13 more)

### Community 7 - "CoursePage.tsx"
Cohesion: 0.10
Nodes (24): Loading(), PathGraph(), Props, ProgressBar(), Props, Props, VideoNode(), Props (+16 more)

### Community 8 - "types/index.ts"
Cohesion: 0.10
Nodes (23): HeatmapProps, LeetcodeHeatmap(), ProfilePage(), authService, AuthState, LOGOUT_REVOKE_TIMEOUT_MS, persistSession(), Handler (+15 more)

### Community 9 - "services/api.ts"
Cohesion: 0.08
Nodes (24): LEVELS, TOPIC_SUGGESTIONS, handleSubmit(), api, queue, RetriableRequest, retryWith(), Recommendation (+16 more)

### Community 10 - "main.py"
Cohesion: 0.12
Nodes (8): get_current_user(), get_activity(), get_profile(), get_stats(), ProfileUpdate, update_profile(), get_db(), _sqlite_foreign_keys()

### Community 11 - "courses.py"
Cohesion: 0.07
Nodes (16): upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), create_course(), delete_course() (+8 more)

### Community 12 - "App.tsx"
Cohesion: 0.09
Nodes (24): App(), ProtectedRoute(), ErrorBoundary, Props, State, Navbar(), CoursePage(), handleShare() (+16 more)

### Community 13 - "test_auth.py"
Cohesion: 0.10
Nodes (24): create_refresh_token(), verify_token(), _b64url(), _claims(), fake_revocation_store(), _hand_built_token(), _me(), _signup_and_verify() (+16 more)

### Community 14 - "react"
Cohesion: 0.12
Nodes (17): react-aria-components@^1.19.0, DatePicker(), CourseCard(), CourseGrid(), Props, useCourse(), useLessons(), DashboardPage() (+9 more)

### Community 15 - "groups"
Cohesion: 0.06
Nodes (33): patterns, patterns, patterns, patterns, actions, base-images, compose-images, google (+25 more)

### Community 16 - "test_email_auth.py"
Cohesion: 0.18
Nodes (27): token_from_link(), _last_link(), _login(), _me(), _signup(), test_forgot_password_does_not_reveal_accounts(), test_google_into_verified_account_keeps_password(), test_google_signup_is_verified() (+19 more)

### Community 17 - "analyze"
Cohesion: 0.06
Nodes (31): name, permissions, runs-on, steps, strategy, timeout-minutes, concurrency, cancel-in-progress (+23 more)

### Community 18 - "Lesson"
Cohesion: 0.11
Nodes (16): Course, Lesson, generate_lesson_quiz(), get_or_generate_quiz(), quiz_possible(), stored_quiz(), other_course(), test_generate_summary_fallback_to_description() (+8 more)

### Community 19 - "account_service.py"
Cohesion: 0.14
Nodes (16): authenticate(), create_user_with_stats(), _find_user(), forgot_password(), _frontend_link(), google_sign_in(), _queue_verification_email(), random_password_hash() (+8 more)

### Community 20 - "schemas/__init__.py"
Cohesion: 0.13
Nodes (13): BaseResponse, TimestampMixin, CourseCreate, CourseDetailResponse, CourseResponse, CourseUpdate, LessonResponse, NotificationResponse (+5 more)

### Community 21 - "package.json"
Cohesion: 0.09
Nodes (29): devDependencies, autoprefixer@^10.5.4, jsdom@^29.1.1, oxlint@^1.71.0, postcss@^8.5.19, prettier@^3.10.3, tailwindcss@^3.4.19, @testing-library/jest-dom@^8.0.0 (+21 more)

### Community 22 - "test_connection_release.py"
Cohesion: 0.14
Nodes (23): extract_video_task(), _assert_released(), _lesson(), _make_guest(), test_extract_task_keeps_description_written_meanwhile(), test_extract_task_releases_connection(), metadata(), test_generate_summary_keeps_fetched_transcript_when_llm_fails() (+15 more)

### Community 23 - "guestDemo.test.tsx"
Cohesion: 0.16
Nodes (19): DemoCallout(), GuestBanner(), HEADLINES, SignupPromptModal(), useEndDemoOnArrival(), useLeaveDemo(), useStartDemo(), start() (+11 more)

### Community 24 - "test_playlists_and_cron.py"
Cohesion: 0.10
Nodes (9): retry_extractions(), cleanup_expired_guests(), cleanup_stuck_imports(), _course_at(), test_cleanup_deletes_only_old_processing_imports(), test_cleanup_keeps_import_that_finishes_meanwhile(), test_cron_endpoints_reject_jwt_signing_key(), test_extract_playlist_failure_removes_course_without_leaking() (+1 more)

### Community 25 - "transcript_providers.py"
Cohesion: 0.15
Nodes (14): configured_providers(), fetch_from_serpapi(), fetch_from_supadata(), _get(), get_transcript(), _pick_serpapi_alternative(), _serpapi_call(), _serpapi_transcript() (+6 more)

### Community 26 - "youtube_service.py"
Cohesion: 0.11
Nodes (10): _clean_caption_text(), extract_playlist_info(), extract_video_id_from_url(), extract_video_metadata(), get_thumbnail(), extract_videos_paced(), retry_incomplete_extractions(), test_youtube_service_honours_max_videos() (+2 more)

### Community 27 - "config.py"
Cohesion: 0.13
Nodes (8): call_gemini(), generate_summary(), is_gemini_ready(), _build_prompt(), _configure_gemini(), get_recommendation(), search_playlists(), test_summaries_are_always_written_in_english()

### Community 28 - "with"
Cohesion: 0.08
Nodes (24): with, category, command_timeout, context, exit-code, fingerprint, format, host (+16 more)

### Community 29 - "auth_service.py"
Cohesion: 0.14
Nodes (13): require_cron_secret(), generate_ws_ticket(), create_access_token(), _create_account_link_token(), create_email_verify_token(), create_password_reset_token(), create_ws_ticket(), password_fingerprint() (+5 more)

### Community 30 - "test_transcripts.py"
Cohesion: 0.15
Nodes (15): transcript_obtainable(), api_keys(), http(), _lesson(), _segments(), task_db(), test_api_no_captions_verdict_is_remembered(), test_backfill_skips_lessons_with_a_transcript_or_api_verdict() (+7 more)

### Community 31 - "email_service.py"
Cohesion: 0.18
Nodes (13): _branded_email(), _log_link_for_dev(), _redact_email(), send_account_exists_email(), send_course_completed(), _send_email(), send_overdue_email(), send_password_reset_email() (+5 more)

### Community 32 - "test_p1_correctness.py"
Cohesion: 0.10
Nodes (6): test_gemini_models_configurable(), test_notes_and_progress_reject_unknown_or_foreign_lessons(), test_summary_and_recommendations_share_model_list(), test_watch_time_bounds(), test_websocket_accepts_joined_friend(), ws_client()

### Community 33 - "NotesPanel.tsx"
Cohesion: 0.13
Nodes (14): flushedSaves, LoadState, NotesPanel(), handleGenerateSummary(), Props, SaveStatus, notesService, GUEST_MAX_PLAYLIST_VIDEOS (+6 more)

### Community 34 - "summary_service.py"
Cohesion: 0.12
Nodes (8): extract_playlist(), consume_guest_quota(), _limit_detail(), refund_guest_quota(), _content_error(), generate_lesson_summary(), generate_summary_for_user(), import_playlist_task()

### Community 35 - "redis_service.py"
Cohesion: 0.17
Nodes (14): _reserve_daily_slot(), cache_curriculum(), cache_progress(), _connect(), _get(), get_cached_curriculum(), get_cached_progress(), get_client() (+6 more)

### Community 36 - "transcript_service.py"
Cohesion: 0.15
Nodes (7): ensure_transcript(), has_usable_text(), known_to_have_no_transcript(), save_transcript(), backfill_transcripts(), lessons_without_transcript(), main()

### Community 37 - "dependencies"
Cohesion: 0.10
Nodes (20): dependencies, axios@^1.22.0, gsap@^3.15.0, @gsap/react@^2.1.2, @internationalized/date@^3.12.2, react@^19.2.7, @react-oauth/google@^0.13.5, react-router-dom@^7.18.7 (+12 more)

### Community 38 - "compilerOptions"
Cohesion: 0.10
Nodes (19): compilerOptions, allowArbitraryExtensions, allowImportingTsExtensions, erasableSyntaxOnly, jsx, lib, module, moduleDetection (+11 more)

### Community 39 - "test_packaging.py"
Cohesion: 0.18
Nodes (8): _is_excluded(), _load_baseline(), _patterns(), test_baseline_refuses_unstamped_database(), test_dockerignore_excludes_local_secrets_and_data(), test_dockerignore_keeps_every_migration(), test_dockerignore_keeps_runtime_files(), test_matcher_sanity()

### Community 40 - "pytest"
Cohesion: 0.19
Nodes (8): Settings, test_dev_and_test_allow_placeholder_secret_key(), test_production_accepts_strong_secret_key(), test_production_defaults_refuse_to_start(), test_production_refuses_cron_secret_equal_to_signing_key(), test_production_refuses_default_or_short_secret_key(), test_settings_normalizes_postgres_scheme(), test_settings_parses_allowed_origins_variants()

### Community 41 - "issue_tokens"
Cohesion: 0.19
Nodes (8): _email_key(), forgot_password(), login(), reset_password(), signup(), start_guest(), verify_email(), issue_tokens()

### Community 42 - "auth.py"
Cohesion: 0.30
Nodes (13): resend_verification(), EmailRequest, GoogleOAuthRequest, LogoutRequest, MessageResponse, RefreshRequest, RefreshTokenResponse, ResetPasswordRequest (+5 more)

### Community 43 - "test_course_access.py"
Cohesion: 0.15
Nodes (11): _read_routes(), test_joined_friend_can_read_course_and_lessons(), test_owner_can_read_own_course(), test_stranger_cannot_mint_share_link(), test_stranger_cannot_read_course_or_lessons(), test_unclaimed_share_link_grants_no_access(), _create_course(), test_course_field_length_limits() (+3 more)

### Community 44 - "QuizPanel.tsx"
Cohesion: 0.17
Nodes (10): LoadState, OPTION_LETTERS, Props, QuizPanel(), generate(), generateButton(), startRun(), handleSearch() (+2 more)

### Community 45 - "compilerOptions"
Cohesion: 0.12
Nodes (16): compilerOptions, allowImportingTsExtensions, erasableSyntaxOnly, lib, module, moduleDetection, noEmit, noFallthroughCasesInSwitch (+8 more)

### Community 46 - "test_rate_limit.py"
Cohesion: 0.17
Nodes (6): enforce(), Limit, counter(), test_enforce_allows_up_to_limit_then_429(), test_enforce_fails_open_without_redis(), tight_limits()

### Community 47 - "logger.py"
Cohesion: 0.24
Nodes (5): _build_formatter(), get_logger(), JsonFormatter, test_default_text_logger_formatter(), test_json_logger_formatter()

### Community 48 - "fixture"
Cohesion: 0.13
Nodes (7): auth_client(), client(), override_get_db(), db_session(), memory_rate_limit(), outbox(), reset_db()

### Community 49 - "test_auth_hardening.py"
Cohesion: 0.12
Nodes (4): checkpw_calls(), test_login_still_accepts_existing_short_password(), test_login_wrong_password_runs_bcrypt_once(), test_signup_is_limited_per_email()

### Community 50 - "test_google_oauth.py"
Cohesion: 0.31
Nodes (11): _good_tokeninfo(), _install(), _login(), test_audience_mismatch_rejected(), test_missing_client_id_returns_503(), test_tokeninfo_client_error_rejected(), test_tokeninfo_network_error_fails_closed(), test_tokeninfo_server_error_fails_closed() (+3 more)

### Community 51 - "test_recommendations.py"
Cohesion: 0.13
Nodes (3): no_cache(), test_gemini_failure_is_generic_and_not_cached(), upstream()

### Community 52 - "test_check_overdue.py"
Cohesion: 0.25
Nodes (9): check_overdue(), check_overdue_courses_task(), _course(), _overdue_count(), sent_emails(), test_completed_course_gets_no_overdue_reminder(), test_future_deadline_gets_no_reminder(), test_overdue_reminder_sent_once_even_after_read() (+1 more)

### Community 53 - "refresh_token"
Cohesion: 0.16
Nodes (8): logout(), refresh_token(), consume_refresh_token(), RedisUnavailableError, revoke_refresh_token(), test_consume_refresh_token_uses_atomic_set_nx(), test_logout_reports_503_when_revocation_store_down(), boom()

### Community 54 - "test_guest.py"
Cohesion: 0.22
Nodes (13): _extract(), _start_guest(), test_consume_is_single_use_and_refund_restores(), test_each_guest_is_a_new_account(), test_failed_guest_import_is_refunded(), test_guest_cannot_log_in_with_password(), test_guest_creation(), test_guest_creation_fails_closed_without_redis() (+5 more)

### Community 55 - "TranscriptUnavailable"
Cohesion: 0.19
Nodes (8): _transcript_error(), TranscriptUnavailable, none(), test_backfill_stops_when_quota_runs_out(), quota(), quota(), test_serpapi_errors_are_classified(), test_supadata_errors_are_classified()

### Community 56 - "_incr_window"
Cohesion: 0.15
Nodes (5): _incr_window(), _FakePipeline, _FakeRedis, test_incr_window_fails_open_on_redis_error(), test_incr_window_uses_redis_pipeline()

### Community 57 - "RichTextEditor.tsx"
Cohesion: 0.16
Nodes (11): @tiptap/extension-highlight@^3.35.2, @tiptap/extension-underline@^3.35.2, @tiptap/react@^3.35.2, @tiptap/starter-kit@^3.35.2, MenuBar(), RichTextEditor(), RichTextEditorProps, @tiptap/extension-highlight (+3 more)

### Community 58 - "hooks"
Cohesion: 0.14
Nodes (13): args, entry, exclude, files, id, language, name, pass_filenames (+5 more)

### Community 59 - "timestampParser.tsx"
Cohesion: 0.29
Nodes (9): dompurify@^3.5.1, html-react-parser@^6.1.5, isTextNode(), processTextNode(), renderRichTextWithTimestamps(), seekVideo(), timeToSeconds(), dompurify (+1 more)

### Community 60 - "backend-image"
Cohesion: 0.17
Nodes (12): runs-on, services, timeout-minutes, POSTGRES_DB, POSTGRES_HOST_AUTH_METHOD, POSTGRES_USER, backend-image, env (+4 more)

### Community 61 - "import_playlist_into_course"
Cohesion: 0.18
Nodes (4): generate_course_phases(), import_playlist_into_course(), _phase_map(), PlaylistImportError

### Community 62 - "test_health.py"
Cohesion: 0.31
Nodes (7): _alembic_version(), _drop_alembic_version(), test_not_ready_when_db_is_unstamped(), test_not_ready_when_db_unreachable_hides_error(), test_not_ready_when_stamp_table_is_empty(), test_ready_accepts_unknown_revision(), test_ready_when_db_is_stamped()

### Community 63 - "test_redis_service.py"
Cohesion: 0.20
Nodes (3): FakeClient, from_url(), fake_from_url()

### Community 64 - "backend"
Cohesion: 0.18
Nodes (11): command, container_name, env_file, environment, image, networks, ports, restart (+3 more)

### Community 67 - "s3_service.py"
Cohesion: 0.20
Nodes (3): delete_file(), get_file_url(), upload_file()

### Community 68 - "_Resp"
Cohesion: 0.24
Nodes (7): get_transcript(), _Resp, test_every_api_out_of_quota_is_quota(), test_no_captions_from_serpapi_doesnt_spend_supadata_credit(), test_serpapi_falls_back_to_the_best_available_track(), test_supadata_is_the_backup_when_serpapi_is_out_of_quota(), test_without_api_keys_nothing_is_called()

### Community 69 - "backend"
Cohesion: 0.20
Nodes (10): build, command, container_name, env_file, ports, restart, volumes, context (+2 more)

### Community 70 - "postgres"
Cohesion: 0.20
Nodes (10): POSTGRES_DB, POSTGRES_PASSWORD, POSTGRES_USER, container_name, environment, image, ports, restart (+2 more)

### Community 71 - "frontend"
Cohesion: 0.20
Nodes (10): VITE_API_URL, command, container_name, environment, image, ports, restart, volumes (+2 more)

### Community 72 - "docker-compose.prod.yml"
Cohesion: 0.20
Nodes (9): networks, youto-net, services, volumes, postgres_data, redis_data, x-logging, driver (+1 more)

### Community 73 - "postgres"
Cohesion: 0.20
Nodes (10): POSTGRES_DB, POSTGRES_PASSWORD, POSTGRES_USER, container_name, environment, image, networks, restart (+2 more)

### Community 74 - "steps"
Cohesion: 0.27
Nodes (10): steps, steps, AWS_HOST, INPUT_TAG, env, id, if, name (+2 more)

### Community 75 - "test.yml"
Cohesion: 0.20
Nodes (9): concurrency, cancel-in-progress, group, name, on, pull_request, workflow_call, permissions (+1 more)

### Community 76 - "steps"
Cohesion: 0.38
Nodes (10): steps, steps, steps, steps, continue-on-error, if, name, run (+2 more)

### Community 77 - "google_oauth"
Cohesion: 0.31
Nodes (4): google_oauth(), GoogleAuthError, GoogleUnavailableError, verify_google_access_token()

### Community 78 - "hash_password"
Cohesion: 0.25
Nodes (5): hash_password(), verify_login_password(), verify_password(), test_password_helpers_handle_malformed_and_long_inputs(), test_reset_password_link_dies_after_password_change()

### Community 79 - "_recommend"
Cohesion: 0.22
Nodes (7): _recommend(), test_cleanup_task_failure_is_logged_not_raised(), test_crashing_guest_recommendation_is_refunded(), boom(), test_failed_guest_recommendation_is_refunded(), test_guest_gets_one_recommendation_cached_ones_are_free(), test_regular_recommendations_are_not_metered()

### Community 80 - "scripts"
Cohesion: 0.22
Nodes (9): scripts, build, dev, format, format:check, lint, preview, test (+1 more)

### Community 81 - "jobs"
Cohesion: 0.22
Nodes (9): jobs, refuse-non-main, test, if, runs-on, steps, timeout-minutes, if (+1 more)

### Community 82 - "ready"
Cohesion: 0.25
Nodes (3): health(), ready(), is_ready()

### Community 84 - "recording_client"
Cohesion: 0.25
Nodes (3): recording_client(), recording_session_factory(), sessions()

### Community 85 - "fixture"
Cohesion: 0.25
Nodes (4): guest(), guest_counter(), _isolated_rate_limits(), rec_stubs()

### Community 86 - "_used"
Cohesion: 0.36
Nodes (8): _lesson_for(), _regular_user(), test_failed_guest_summary_is_refunded(), test_guest_gets_one_summary(), test_guest_summary_needs_course_access_first(), test_quota_is_noop_for_regular_users(), test_regular_summaries_are_not_metered(), _used()

### Community 87 - "options"
Cohesion: 0.36
Nodes (8): logging, driver, options, max-file, max-size, logging, logging, options

### Community 88 - "build-and-deploy.yml"
Cohesion: 0.25
Nodes (7): concurrency, cancel-in-progress, group, env, IMAGE_NAME, REGISTRY, name

### Community 89 - "image_tag"
Cohesion: 0.25
Nodes (8): description, required, image_tag, on, push, workflow_dispatch, branches, inputs

### Community 90 - "backend-checks"
Cohesion: 0.25
Nodes (8): runs-on, services, timeout-minutes, backend-checks, image, options, ports, redis

### Community 92 - "GoogleProfile"
Cohesion: 0.33
Nodes (5): GoogleProfile, captured_emails(), google_login(), login(), _isolated_rate_limits()

### Community 93 - "vercelConfig.test.ts"
Cohesion: 0.29
Nodes (5): config, HeaderRule, headers, headers, rewrites

### Community 94 - "env"
Cohesion: 0.38
Nodes (7): env, APP_ENV, DATABASE_URL, IMAGE, REDIS_URL, SECRET_KEY, env

### Community 95 - "jobs"
Cohesion: 0.29
Nodes (7): runs-on, timeout-minutes, jobs, frontend-checks, scripts-checks, runs-on, timeout-minutes

### Community 96 - "test_backup_postgres.sh script"
Cohesion: 0.52
Nodes (6): backup_files(), fail(), new_repo(), pass(), run_backup(), test_backup_postgres.sh script

### Community 100 - "healthcheck"
Cohesion: 0.53
Nodes (6): interval, retries, test, timeout, healthcheck, healthcheck

### Community 101 - "redis"
Cohesion: 0.33
Nodes (6): container_name, image, networks, restart, volumes, redis

### Community 102 - "redis"
Cohesion: 0.33
Nodes (6): container_name, image, ports, restart, volumes, redis

### Community 103 - ".oxlintrc.json"
Cohesion: 0.33
Nodes (5): plugins, rules, react/only-export-components, react/rules-of-hooks, $schema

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

### Community 110 - "_ago"
Cohesion: 0.50
Nodes (5): _ago(), _guest_user(), test_delete_expired_guests_uses_ttl_setting(), test_delete_expired_guests_without_guests_is_noop(), test_retry_cron_removes_expired_guests()

### Community 111 - "test_playlist_cap_is_applied_even_if_extractor_ignores_it"
Cohesion: 0.40
Nodes (4): import_stubs(), playlist(), test_playlist_cap_is_applied_even_if_extractor_ignores_it(), _videos()

### Community 112 - "services"
Cohesion: 0.40
Nodes (4): services, volumes, postgres_data, redis_data

### Community 113 - "depends_on"
Cohesion: 0.40
Nodes (5): depends_on, postgres, redis, condition, condition

### Community 114 - "healthcheck"
Cohesion: 0.40
Nodes (5): interval, retries, test, timeout, healthcheck

### Community 115 - "depends_on"
Cohesion: 0.40
Nodes (5): depends_on, postgres, redis, condition, condition

### Community 116 - "with"
Cohesion: 0.40
Nodes (5): with, cache, cache-dependency-path, node-version, python-version

### Community 119 - "environment"
Cohesion: 0.50
Nodes (4): environment, APP_ENV, DATABASE_URL, REDIS_URL

## Knowledge Gaps
- **1 isolated node(s):** `youto-backend`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 786 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **22 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `User` connect `User` to `guest_service.py`, `test_quiz.py`, `main.py`, `courses.py`, `test_email_auth.py`, `Lesson`, `account_service.py`, `auth_service.py`, `test_p1_correctness.py`, `summary_service.py`, `issue_tokens`, `auth.py`, `test_course_access.py`, `test_auth_hardening.py`, `test_google_oauth.py`, `refresh_token`, `test_guest.py`, `recommend`, `_used`, `get_notifications`, `_ago`, `get_me`?**
  _High betweenness centrality (0.054) - this node is a cross-community bridge._
- **Are the 68 inferred relationships involving `User` (e.g. with `get_current_user()` and `get_me()`) actually correct?**
  _`User` has 68 INFERRED edges - model-reasoned connections that need verification._
- **What connects `youto-backend` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `AgentDock.tsx` be split into smaller, more focused modules?**
  _Cohesion score 0.05627705627705628 - nodes in this community are weakly interconnected._
- **Why does `Lesson` connect `Lesson` to `test_p1_correctness.py`, `guest_service.py`, `summary_service.py`, `User`, `transcript_service.py`, `test_quiz.py`, `courses.py`, `test_course_access.py`, `test_rate_limit.py`, `test_recommendations.py`, `test_check_overdue.py`, `test_connection_release.py`, `test_guest.py`, `_used`, `youtube_service.py`, `import_playlist_into_course`, `test_transcripts.py`?**
  _High betweenness centrality (0.021) - this node is a cross-community bridge._
- **Are the 31 inferred relationships involving `Lesson` (e.g. with `get_course_friends()` and `get_course_lessons()`) actually correct?**
  _`Lesson` has 31 INFERRED edges - model-reasoned connections that need verification._
- **Should `guest_service.py` be split into smaller, more focused modules?**
  _Cohesion score 0.09480519480519481 - nodes in this community are weakly interconnected._