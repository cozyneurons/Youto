# YouTube Course Converter - Frontend Architecture

## 🎨 FRONTEND ARCHITECTURE

```text
frontend/
├── public/
│   ├── favicon.svg
│   ├── icons.svg
│   └── code-graph.html               # Graphify code map (youto.app/code-graph.html)
│
├── src/
│   ├── components/                   # Reusable UI components
│   │   ├── agent/                    # AI mascot (see docs/product/AI_MASCOT.md)
│   │   │   ├── AgentDock.tsx         # Floating, draggable button + speech bubble
│   │   │   ├── AgentMascot.tsx       # SVG character, moods, eye tracking
│   │   │   └── agentGeometry.ts      # Placement maths
│   │   │
│   │   ├── auth/                     # Auth components
│   │   │   ├── AuthCard.tsx
│   │   │   ├── DemoCallout.tsx       # "Try the demo" (guest account)
│   │   │   ├── GoogleAuth.tsx
│   │   │   ├── LoginForm.tsx
│   │   │   ├── ResendVerification.tsx
│   │   │   ├── SignupForm.tsx
│   │   │   └── icons.tsx
│   │   │
│   │   ├── common/
│   │   │   ├── Navbar.tsx
│   │   │   ├── GuestBanner.tsx       # Guest allowances banner
│   │   │   ├── SignupPromptModal.tsx # Shown when a guest limit is hit
│   │   │   ├── Loading.tsx
│   │   │   ├── ErrorBoundary.tsx
│   │   │   └── date-picker.tsx       # Course deadline picker (+ date-picker.css)
│   │   │
│   │   ├── course/                   # Course path components
│   │   │   ├── PathGraph.tsx         # Curvy SVG path with video nodes
│   │   │   ├── VideoNode.tsx         # Single node (thumbnail + title)
│   │   │   └── ProgressBar.tsx       # X of N videos completed
│   │   │
│   │   ├── dashboard/
│   │   │   └── CourseGrid.tsx        # Grid of courses
│   │   │
│   │   ├── profile/
│   │   │   └── LeetcodeHeatmap.tsx   # Activity heatmap
│   │   │
│   │   ├── tour/                     # First-visit guided tour (docs/product/GUIDED_TOUR.md)
│   │   │   ├── GuidedTour.tsx
│   │   │   └── tourSteps.ts
│   │   │
│   │   ├── tutor/                    # "Ask about this video" (AI tutor)
│   │   │   ├── TutorPanel.tsx        # Chat panel beside the video, saved chat, moment chip
│   │   │   └── TutorAnswer.tsx       # Safe answer rendering, [m:ss] as play buttons
│   │   │
│   │   └── video/                    # Lesson page components
│   │       ├── VideoPlayer.tsx       # YouTube embed wrapper (reports its time to playerStore)
│   │       ├── NotesPanel.tsx        # Notes + AI summary panel
│   │       ├── RichTextEditor.tsx    # TipTap editor with clickable timestamps
│   │       └── QuizPanel.tsx         # Per-video AI multiple-choice quiz
│   │
│   ├── pages/                        # Full page components (routes in App.tsx)
│   │   ├── HomePage.tsx              # /
│   │   ├── LoginPage.tsx             # /login
│   │   ├── SignupPage.tsx            # /signup
│   │   ├── VerifyEmailPage.tsx       # /verify-email
│   │   ├── ForgotPasswordPage.tsx    # /forgot-password
│   │   ├── ResetPasswordPage.tsx     # /reset-password
│   │   ├── DashboardPage.tsx         # /dashboard
│   │   ├── UploadPage.tsx            # /upload
│   │   ├── PlaylistImportPage.tsx    # /playlist
│   │   ├── CoursePage.tsx            # /course/:id (curvy path + nodes)
│   │   ├── LessonPage.tsx            # /course/:courseId/lesson/:lessonId
│   │   ├── DiscoverPage.tsx          # /discover (AI course recommendations)
│   │   ├── JoinCoursePage.tsx        # /join/:token (shared course invite)
│   │   ├── ProfilePage.tsx           # /profile
│   │   └── NotFoundPage.tsx
│   │
│   ├── hooks/                        # Custom React hooks
│   │   ├── useAgentActions.ts        # Offer actions in the mascot's bubble
│   │   ├── useCourse.ts              # Fetch course
│   │   ├── useDemo.ts                # Start a guest demo
│   │   ├── usePlayerClock.ts         # Follow the YouTube embed's current time
│   │   ├── useProgress.ts            # Get user progress
│   │   ├── useScrollReveal.ts        # Intersection observer for node reveal
│   │   └── useVideoPlayer.ts         # Video player logic
│   │
│   ├── services/                     # API services (all network calls)
│   │   ├── api.ts                    # Axios instance + base URL, auto-refresh on 401
│   │   ├── authService.ts            # Login, signup, Google, guest, logout
│   │   ├── courseService.ts          # Courses, lessons
│   │   ├── notesService.ts           # Save/fetch notes per lesson
│   │   ├── progressService.ts        # Track user progress
│   │   ├── quizService.ts            # Get/generate lesson quizzes
│   │   ├── recommendationService.ts  # Discover recommendations
│   │   ├── tutorService.ts           # AI tutor chat: get, ask, clear
│   │   └── uploadService.ts          # Import a YouTube playlist URL
│   │
│   ├── store/                        # Zustand state management
│   │   ├── agentStore.ts             # Mascot state + withAgent()
│   │   ├── authStore.ts              # User auth state
│   │   ├── courseStore.ts            # Course/lesson data
│   │   ├── notificationStore.ts      # In-app notifications
│   │   ├── playerStore.ts            # The lesson video's current time
│   │   ├── progressStore.ts          # User progress
│   │   └── uiStore.ts                # Loading/error, sign-up prompt, tour
│   │
│   ├── types/                        # TypeScript types
│   │   ├── index.ts
│   │   ├── course.ts
│   │   ├── notification.ts
│   │   ├── progress.ts
│   │   ├── quiz.ts
│   │   ├── tutor.ts
│   │   └── user.ts
│   │
│   ├── utils/                        # Utility functions
│   │   ├── agentStorage.ts           # Mascot's remembered spot
│   │   ├── constants.ts              # App constants (incl. guest allowances)
│   │   ├── errors.ts                 # API error helpers
│   │   ├── formatters.ts             # Format time, etc
│   │   ├── localStorage.ts           # Local storage helpers
│   │   ├── navigation.ts
│   │   ├── timestampParser.tsx       # Clickable timestamps; DOMPurify sanitizing
│   │   ├── tourStorage.ts            # Tour "seen" flag
│   │   ├── validators.ts             # Validate forms
│   │   └── videoControl.ts           # Seek the player from notes
│   │
│   ├── styles/                       # Global styles
│   │   ├── globals.css               # Tailwind imports
│   │   ├── variables.css             # CSS variables
│   │   ├── rich-text.css             # TipTap editor styles
│   │   └── agent.css                 # Mascot animations
│   │
│   ├── __tests__/                    # Vitest + React Testing Library
│   ├── App.tsx                       # Routes + AgentDock (GuidedTour mounts in HomePage)
│   └── main.tsx                      # React root
│
├── index.html                        # HTML entry point
├── package.json
├── package-lock.json
├── vite.config.ts
├── vitest.config.ts
├── vercel.json                       # Vercel SPA config
├── tsconfig.json
├── tailwind.config.js
├── postcss.config.js
├── Dockerfile                        # Unused by deploys (frontend ships via Vercel)
├── nginx.conf
└── .env.example
```

### Frontend Component Hierarchy
```text
App
├── Router
│   ├── HomePage
│   │   ├── Navbar
│   │   └── GuidedTour (first-visit offer, replay from the navbar)
│   ├── DashboardPage
│   │   ├── Navbar
│   │   └── CourseGrid
│   ├── UploadPage / PlaylistImportPage
│   │   ├── Form (YouTube playlist URL input)
│   │   └── Import status polling
│   ├── CoursePage
│   │   ├── Navbar
│   │   ├── ProgressBar (X of N completed)
│   │   └── PathGraph
│   │       └── VideoNode[] (one per playlist video, in order)
│   ├── LessonPage
│   │   ├── Navbar
│   │   ├── VideoPlayer (YouTube embed)
│   │   ├── NotesPanel (TipTap RichTextEditor + AI summary)
│   │   ├── QuizPanel (AI multiple-choice quiz)
│   │   └── TutorPanel (AI tutor chat, opened from the mascot)
│   ├── DiscoverPage · ProfilePage · JoinCoursePage
│   └── Login / Signup / VerifyEmail / ForgotPassword / ResetPassword
├── SignupPromptModal (guest demo; GuestBanner sits under the Navbar)
├── AgentDock (AI mascot, hidden on auth pages)
└── ErrorBoundary
```

### UI/UX Philosophy
```text
Neo-brutalist look (ink outlines, hard shadows), built with Tailwind.
Animations respect prefers-reduced-motion.

CoursePage:
- Single curvy SVG path drawn top to bottom
- Nodes placed along the path, one per video, in playlist order
- Each node: video thumbnail + title only
- Nodes are revealed progressively as the user scrolls down
  (Intersection Observer — no locking, all nodes freely clickable)
- The dotted path turns green up to the current video; completed nodes are marked
- Progress bar at the top: plain "X / N completed"

LessonPage:
- YouTube embedded player
- Notes in a TipTap rich-text editor, auto-saved per lesson; typed timestamps
  (e.g. 01:23) become buttons that seek the video
- AI summary (Gemini) and a per-video AI quiz (10 MCQs), both built from the
  transcript, fetched on demand
```

---

## 📊 State Management Flow (Zustand)

```text
Frontend State Structure:

authStore:
├── user, token (JWT access token), isAuthenticated, isLoading, error
├── login(email, password) / signup(email, password, name?)
├── loginWithGoogle(idToken) / startDemo()
├── verifyEmail(token) / resetPassword(token, password)
├── logout()
└── setUser(userData) / hydrate()

courseStore:
├── courses [] / currentCourse {} / lessons [] (sorted by order_index)
├── fetchCourses() / fetchCourse(id) / fetchLessons(courseId)
├── renameCourse(id, title) / deleteCourse(id) / updateCourseDeadline(id, deadline)
└── setCurrentCourse(course) / clearCurrent()

progressStore:
├── completedLessons {} (keyed by lesson_id) / courseProgress
├── fetchProgress(userId, courseId)
└── markComplete(lessonId) / setCompleted(lessonId, value)

notificationStore:
├── notifications []
└── fetchNotifications() / markAsRead(id)

uiStore:
├── isLoading, error, currentPage
├── signupPrompt (guest limit modal) → openSignupPrompt() / closeSignupPrompt()
└── tourOpen → startTour() / closeTour()

agentStore:
└── mascot mode, target, mood, message, actions; withAgent() wraps AI calls

playerStore:
└── currentTime (whole seconds, null until the embed reports), for the tutor's moment chip
```
