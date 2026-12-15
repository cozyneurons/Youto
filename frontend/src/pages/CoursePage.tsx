import { useState, useEffect, useRef } from "react";
import { useParams, Link } from "react-router-dom";
import Navbar from "../components/common/Navbar";
import PathGraph from "../components/course/PathGraph";
import ProgressBar from "../components/course/ProgressBar";
import Loading from "../components/common/Loading";
import { useCourse } from "../hooks/useCourse";
import { useProgress } from "../hooks/useProgress";
import api from "../services/api";
import {
  IMPORT_FAILED_MESSAGE,
  IMPORT_POLL_INTERVAL_MS,
  IMPORT_TIMEOUT_MS,
} from "../services/uploadService";
import { useCourseStore } from "../store/courseStore";
import { useProgressStore } from "../store/progressStore";
import { API_BASE_URL } from "../utils/constants";
import { useAuthStore } from "../store/authStore";
import { getErrorMessage } from "../utils/errors";

export interface FriendProgress {
  user_id: number;
  name: string;
  avatar_url: string | null;
  active_index: number;
}

export default function CoursePage() {
  const { id } = useParams<{ id: string }>();
  const courseId = Number(id);
  const { course, lessons, isLoading, error } = useCourse(courseId);
  const { courseProgress, completedLessons } = useProgress(courseId);
  const { user } = useAuthStore();
  const fetchCourse = useCourseStore((s) => s.fetchCourse);
  const fetchProgress = useProgressStore((s) => s.fetchProgress);
  const isImporting = course?.id === courseId && course.import_status === "processing";
  // The course id whose playlist import this page saw in progress (FE-6).
  const importingCourseId = useRef<number | null>(null);
  const [importTimedOut, setImportTimedOut] = useState(false);

  // While the playlist import runs, re-fetch until the course is ready (or the import fails:
  // the placeholder course is deleted, so the fetch 404s and the error screen shows).
  useEffect(() => {
    if (!isImporting) return;
    importingCourseId.current = courseId;
    setImportTimedOut(false);
    const startedAt = Date.now();
    const timer = window.setInterval(() => {
      if (Date.now() - startedAt > IMPORT_TIMEOUT_MS) {
        window.clearInterval(timer);
        setImportTimedOut(true);
        return;
      }
      fetchCourse(courseId);
    }, IMPORT_POLL_INTERVAL_MS);
    return () => window.clearInterval(timer);
  }, [isImporting, courseId, fetchCourse]);

  // When the import finishes, the lesson count changed: reload progress.
  const userId = user?.id;
  useEffect(() => {
    if (!isImporting && course && importingCourseId.current === courseId) {
      importingCourseId.current = null;
      if (userId) fetchProgress(userId, courseId);
    }
  }, [isImporting, course, courseId, userId, fetchProgress]);

  const [friends, setFriends] = useState<FriendProgress[]>([]);
  const [isSharing, setIsSharing] = useState(false);
  const [isCopied, setIsCopied] = useState(false);
  const [shareMessage, setShareMessage] = useState("");
  const shareMessageTimeoutRef = useRef<number | null>(null);
  const currentShareCourseId = useRef(courseId);

  useEffect(() => {
    currentShareCourseId.current = courseId;
    // Clear state on course change
    if (shareMessageTimeoutRef.current !== null) {
      window.clearTimeout(shareMessageTimeoutRef.current);
      shareMessageTimeoutRef.current = null;
    }
    setIsCopied(false);
    setShareMessage("");
    setIsSharing(false);

    return () => {
      if (shareMessageTimeoutRef.current !== null) {
        window.clearTimeout(shareMessageTimeoutRef.current);
      }
    };
  }, [courseId]);

  useEffect(() => {
    // Fetch friends initially
    const fetchFriends = async () => {
      try {
        const res = await api.get(`/api/courses/${courseId}/friends`);
        setFriends(res.data);
      } catch (e) {
        console.error("Failed to fetch friends", e);
      }
    };
    if (user) fetchFriends();
  }, [courseId, user]);

  useEffect(() => {
    if (!user) return;

    let ws: WebSocket | null = null;
    let isSubscribed = true;
    let retryTimeout: number | null = null;
    let retryCount = 0;

    const connectWs = async () => {
      try {
        const ticketRes = await api.post("/api/ws/ticket");
        if (!isSubscribed) return;

        const ticket = ticketRes.data.ticket;
        const wsUrl =
          API_BASE_URL.replace("http", "ws") + `/api/ws/courses/${courseId}/ws?ticket=${ticket}`;
        ws = new WebSocket(wsUrl);

        ws.onopen = () => {
          retryCount = 0;
          console.log("WebSocket connected");
        };

        ws.onmessage = (event) => {
          if (!isSubscribed) return;
          try {
            const data = JSON.parse(event.data);
            if (data.type === "PROGRESS_UPDATE" && data.completed) {
              if (data.user_id !== user.id) {
                // Refetch friends
                api
                  .get(`/api/courses/${courseId}/friends`)
                  .then((res) => {
                    if (isSubscribed) setFriends(res.data);
                  })
                  .catch(console.error);
              }
            }
          } catch (e) {
            console.error("Error parsing WS message", e);
          }
        };

        const scheduleRetry = () => {
          if (!isSubscribed || retryCount >= 10) return;
          const delay = Math.min(1000 * Math.pow(2, retryCount), 30000);
          retryCount++;
          retryTimeout = window.setTimeout(connectWs, delay);
        };

        ws.onclose = (event) => {
          if (event.code === 1008 || event.code === 401 || event.code === 403) return;
          scheduleRetry();
        };

        ws.onerror = () => {
          if (ws) ws.close();
        };
      } catch (err: any) {
        console.error("Failed to connect to WebSocket", err);
        if (!isSubscribed) return;

        if (err.response?.status === 401 || err.response?.status === 403) {
          return;
        }

        if (retryCount >= 10) return;
        const delay = Math.min(1000 * Math.pow(2, retryCount), 30000);
        retryCount++;
        retryTimeout = window.setTimeout(connectWs, delay);
      }
    };

    connectWs();

    return () => {
      isSubscribed = false;
      if (retryTimeout !== null) {
        window.clearTimeout(retryTimeout);
      }
      if (ws) {
        ws.onclose = null;
        ws.onerror = null;
        ws.close();
      }
    };
  }, [courseId, user]);

  const handleShare = async () => {
    const targetCourseId = courseId;
    if (shareMessageTimeoutRef.current !== null) {
      window.clearTimeout(shareMessageTimeoutRef.current);
      shareMessageTimeoutRef.current = null;
    }
    setIsSharing(true);
    setIsCopied(false);
    setShareMessage("");
    try {
      const res = await api.post(`/api/courses/${targetCourseId}/share`);
      if (currentShareCourseId.current !== targetCourseId) return;
      const token = res.data.token;
      const joinUrl = `${window.location.origin}/join/${token}`;
      try {
        await navigator.clipboard.writeText(joinUrl);
        if (currentShareCourseId.current !== targetCourseId) return;
        setShareMessage("Link Copied!");
        setIsCopied(true);
      } catch {
        if (currentShareCourseId.current !== targetCourseId) return;
        setShareMessage(`Invite link generated: ${joinUrl} (copy manually)`);
      }
    } catch (e: any) {
      if (currentShareCourseId.current !== targetCourseId) return;
      setShareMessage(getErrorMessage(e, "Failed to share course."));
    } finally {
      if (currentShareCourseId.current === targetCourseId) {
        setIsSharing(false);
        shareMessageTimeoutRef.current = window.setTimeout(() => {
          if (currentShareCourseId.current === targetCourseId) {
            setShareMessage("");
            setIsCopied(false);
            shareMessageTimeoutRef.current = null;
          }
        }, 5000); // Reset button back after 5 seconds
      }
    }
  };

  if (!Number.isFinite(courseId))
    return (
      <>
        <Navbar />
        <div className="error-screen">
          <p>Course not found.</p>
          <Link to="/dashboard" className="btn btn-primary btn-sm">
            Back to Dashboard
          </Link>
        </div>
      </>
    );

  // Until this course's fetch starts, the store may still hold the previously viewed one.
  if (isLoading || (course && course.id !== courseId))
    return (
      <>
        <Navbar />
        <Loading text="Loading course…" />
      </>
    );
  if (!course) {
    const importFailed = !!error && importingCourseId.current === courseId;
    return (
      <>
        <Navbar />
        <div className="error-screen">
          <p>{importFailed ? IMPORT_FAILED_MESSAGE : (error ?? "Course not found.")}</p>
          <Link to="/dashboard" className="btn btn-primary btn-sm">
            Back to Dashboard
          </Link>
        </div>
      </>
    );
  }

  return (
    <div className="page">
      <Navbar />
      <main className="container course-main">
        <header className="course-header">
          <Link
            to="/dashboard"
            className="back-link"
            style={{ display: "block", marginBottom: "12px" }}
          >
            ← Back to Dashboard
          </Link>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <h1 className="page-title" style={{ margin: 0 }}>
              {course.title}
            </h1>

            <div style={{ position: "relative" }}>
              <button
                onClick={handleShare}
                disabled={isSharing || isCopied}
                className={isCopied ? "btn" : "btn btn-outline"}
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: "8px",
                  ...(isCopied
                    ? {
                        background: "var(--success, #a9e76c)",
                        color: "var(--ink, #171717)",
                        border: "2px solid var(--ink, #171717)",
                        cursor: "not-allowed",
                        opacity: 1,
                        fontWeight: 700,
                        boxShadow: "3px 3px 0 var(--ink, #171717)",
                      }
                    : {}),
                }}
              >
                {isCopied ? (
                  <>
                    <svg
                      width="16"
                      height="16"
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="2.5"
                      strokeLinecap="round"
                      strokeLinejoin="round"
                    >
                      <polyline points="20 6 9 17 4 12"></polyline>
                    </svg>
                    Link Copied!
                  </>
                ) : (
                  <>
                    <svg
                      width="16"
                      height="16"
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="2"
                      strokeLinecap="round"
                      strokeLinejoin="round"
                    >
                      <circle cx="18" cy="5" r="3"></circle>
                      <circle cx="6" cy="12" r="3"></circle>
                      <circle cx="18" cy="19" r="3"></circle>
                      <line x1="8.59" y1="13.51" x2="15.42" y2="17.49"></line>
                      <line x1="15.41" y1="6.51" x2="8.59" y2="10.49"></line>
                    </svg>
                    {isSharing ? "Generating..." : "Share Path"}
                  </>
                )}
              </button>
              {shareMessage && !isCopied && (
                <div
                  style={{
                    position: "absolute",
                    top: "100%",
                    right: "0",
                    marginTop: "8px",
                    padding: "8px 12px",
                    background: "var(--bg-elevated)",
                    border: "1px solid var(--color-border)",
                    borderRadius: "var(--radius-sm)",
                    fontSize: "12px",
                    whiteSpace: "nowrap",
                    zIndex: 10,
                  }}
                >
                  {shareMessage}
                </div>
              )}
            </div>
          </div>

          {courseProgress && (
            <div style={{ marginTop: "16px" }}>
              <ProgressBar completed={courseProgress.completed} total={courseProgress.total} />
            </div>
          )}

          {friends.length > 0 && (
            <div
              style={{
                marginTop: "16px",
                display: "flex",
                alignItems: "center",
                gap: "8px",
                fontSize: "14px",
                color: "var(--text-secondary)",
              }}
            >
              <span>
                Shared with {friends.length} friend{friends.length !== 1 ? "s" : ""}:
              </span>
              <div style={{ display: "flex", gap: "4px" }}>
                {friends.map((f) => (
                  <div
                    key={f.user_id}
                    title={f.name}
                    style={{
                      width: "24px",
                      height: "24px",
                      borderRadius: "50%",
                      background: "var(--accent)",
                      color: "#fff",
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "center",
                      fontSize: "12px",
                      fontWeight: "bold",
                    }}
                  >
                    {f.avatar_url ? (
                      <img
                        src={f.avatar_url}
                        alt={f.name}
                        style={{ width: "100%", height: "100%", borderRadius: "50%" }}
                      />
                    ) : (
                      f.name.charAt(0).toUpperCase()
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}
        </header>

        {isImporting ? (
          <p className="empty-state" role="status">
            {importTimedOut
              ? "This import is taking longer than expected. Reload the page to check again."
              : "Importing playlist… this page updates automatically."}
          </p>
        ) : lessons.length > 0 ? (
          <PathGraph
            lessons={lessons}
            courseId={courseId}
            completedLessons={completedLessons}
            friends={friends}
            currentUser={{
              user_id: user?.id || 0,
              name: user?.name || "You",
              avatar_url: user?.avatar_url || null,
              active_index:
                lessons.findIndex((l) => !completedLessons[l.id]) === -1
                  ? lessons.length
                  : lessons.findIndex((l) => !completedLessons[l.id]),
            }}
          />
        ) : (
          <p className="empty-state">No lessons found for this course.</p>
        )}
      </main>
    </div>
  );
}
