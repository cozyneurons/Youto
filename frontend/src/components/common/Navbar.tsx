import { useState, useEffect } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { useAuthStore } from "../../store/authStore";
import { useNotificationStore } from "../../store/notificationStore";
import { useUIStore } from "../../store/uiStore";
import GuestBanner from "./GuestBanner";

export default function Navbar() {
  const { user, isAuthenticated } = useAuthStore();
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const startTour = useUIStore((s) => s.startTour);

  // The tour walks through the home page, so replaying it from elsewhere goes home first.
  const replayTour = () => {
    if (pathname !== "/") navigate("/");
    startTour();
  };

  const { notifications, fetchNotifications, markAsRead } = useNotificationStore();
  const [showNotifications, setShowNotifications] = useState(false);

  useEffect(() => {
    if (isAuthenticated) {
      fetchNotifications();
    }
  }, [isAuthenticated, fetchNotifications]);

  const toggleNotifications = () => setShowNotifications((prev) => !prev);

  const nav = (
    <nav className="navbar">
      {/* Left Navigation Group */}
      <div className="navbar-left">
        <Link to="/" className="navbar-brand">
          <svg
            width="24"
            height="24"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
          >
            <polygon points="5 3 19 12 5 21 5 3" />
          </svg>
          Youto
        </Link>

        {/* Main Nav Links (Left aligned) */}
        <div className="navbar-nav">
          <Link to="/" className="nav-link">
            Home
          </Link>
          <Link to="/dashboard" className="nav-link" data-tour="nav-dashboard">
            Dashboard
          </Link>
          <Link to="/discover" className="nav-link" data-tour="nav-discover">
            Discover
          </Link>
        </div>
      </div>

      {/* Right Actions Group */}
      <div className="navbar-actions">
        <button
          type="button"
          onClick={replayTour}
          className="btn btn-ghost btn-sm"
          data-tour="tour-replay"
          aria-label="Replay the site tour"
          title="Replay the site tour"
        >
          <svg
            width="18"
            height="18"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
          >
            <circle cx="12" cy="12" r="10" />
            <path d="M9.1 9a3 3 0 0 1 5.8 1c0 2-3 3-3 3" />
            <path d="M12 17h.01" />
          </svg>
          <span className="hidden sm:inline">Tour</span>
        </button>
        {isAuthenticated ? (
          <>
            <div style={{ position: "relative" }}>
              <button
                onClick={toggleNotifications}
                className="btn btn-ghost btn-sm"
                style={{ padding: "8px", borderRadius: "8px", position: "relative" }}
                title="Notifications"
              >
                <svg
                  width="18"
                  height="18"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                >
                  <path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"></path>
                  <path d="M13.73 21a2 2 0 0 1-3.46 0"></path>
                </svg>
                {notifications.length > 0 && (
                  <span
                    style={{
                      position: "absolute",
                      top: "2px",
                      right: "4px",
                      background: "var(--danger, #ef4444)",
                      width: "10px",
                      height: "10px",
                      borderRadius: "50%",
                      border: "2px solid var(--nav-bg)",
                    }}
                  ></span>
                )}
              </button>
              {showNotifications && (
                <div
                  style={{
                    position: "absolute",
                    top: "100%",
                    right: "0",
                    width: "300px",
                    maxWidth: "calc(100vw - 32px)",
                    background: "var(--bg-surface)",
                    border: "1px solid var(--color-border)",
                    borderRadius: "var(--radius-md)",
                    padding: "8px",
                    zIndex: 100,
                    boxShadow: "var(--shadow-md)",
                    marginTop: "8px",
                  }}
                >
                  <h4
                    style={{
                      margin: "0 0 8px",
                      fontSize: "14px",
                      borderBottom: "1px solid var(--color-border)",
                      paddingBottom: "4px",
                    }}
                  >
                    Notifications
                  </h4>
                  {notifications.length === 0 ? (
                    <div style={{ fontSize: "13px", color: "var(--text-muted)" }}>
                      No unread notifications
                    </div>
                  ) : (
                    <div
                      style={{
                        maxHeight: "300px",
                        overflowY: "auto",
                        display: "flex",
                        flexDirection: "column",
                        gap: "8px",
                      }}
                    >
                      {notifications.map((n) => (
                        <div
                          key={n.id}
                          style={{
                            display: "flex",
                            justifyContent: "space-between",
                            alignItems: "center",
                            fontSize: "13px",
                            background: "var(--bg-elevated)",
                            padding: "8px",
                            borderRadius: "var(--radius-sm)",
                          }}
                        >
                          <div style={{ minWidth: 0, overflowWrap: "anywhere" }}>
                            <div>{n.message}</div>
                            <div style={{ fontSize: "11px", color: "var(--text-muted)" }}>
                              {new Date(n.created_at).toLocaleDateString()}
                            </div>
                          </div>
                          <button
                            onClick={() => {
                              markAsRead(n.id);
                              if (n.course_id) navigate(`/course/${n.course_id}`);
                            }}
                            className="btn btn-sm"
                            style={{ padding: "2px 6px" }}
                          >
                            View
                          </button>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>

            <Link
              to="/profile"
              className="avatar"
              data-tour="account"
              title={user?.is_guest ? "Guest (demo)" : "Profile"}
              aria-label={user?.is_guest ? "Profile (guest demo account)" : "Profile"}
              style={{ marginLeft: "4px", cursor: "pointer" }}
            >
              {user?.name?.charAt(0).toUpperCase() || "U"}
            </Link>
          </>
        ) : (
          <>
            <Link
              to="/login"
              className="btn btn-primary btn-sm"
              data-tour="account"
              style={{ fontWeight: 500, marginLeft: "8px" }}
            >
              Log in
            </Link>
          </>
        )}
      </div>
    </nav>
  );

  return (
    <>
      {nav}
      <GuestBanner />
    </>
  );
}
