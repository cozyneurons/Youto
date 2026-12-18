import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { AxiosError, type AxiosResponse } from "axios";
import { MemoryRouter, Navigate, Route, Routes } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import DemoCallout from "../components/auth/DemoCallout";
import GuestBanner from "../components/common/GuestBanner";
import SignupPromptModal from "../components/common/SignupPromptModal";
import { useEndDemoOnArrival } from "../hooks/useDemo";
import { authService } from "../services/authService";
import { useAuthStore } from "../store/authStore";
import { useUIStore } from "../store/uiStore";
import type { User } from "../types";
import { ls } from "../utils/localStorage";

const member: User = {
  id: 1,
  email: "ada@example.com",
  name: "Ada",
  avatar_url: null,
  created_at: null,
  is_guest: false,
};
const guest: User = {
  id: 2,
  email: "guest-0f3a@guest.youto.invalid",
  name: "Guest",
  avatar_url: null,
  created_at: null,
  is_guest: true,
};

function signIn(user: User) {
  ls.setToken("access-1");
  ls.setRefreshToken("refresh-1");
  ls.setUser(user);
  useAuthStore.setState({ user, token: "access-1", isAuthenticated: true });
}

// Stand-ins for the real pages: /signup and /login end the demo on arrival, and the
// dashboard is guarded like App's ProtectedRoute (signed-out visitors go to /login).
function ArrivalPage({ label }: { label: string }) {
  useEndDemoOnArrival();
  return <p>{label}</p>;
}

function GuardedDashboard() {
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);
  return isAuthenticated ? <p>Dashboard page</p> : <Navigate to="/login" replace />;
}

function renderWithRoutes(ui: React.ReactElement, path = "/dashboard") {
  return render(
    <MemoryRouter initialEntries={[path]}>
      {ui}
      <Routes>
        <Route path="/dashboard" element={<GuardedDashboard />} />
        <Route path="/signup" element={<ArrivalPage label="Signup page" />} />
        <Route path="/login" element={<ArrivalPage label="Login page" />} />
      </Routes>
    </MemoryRouter>
  );
}

beforeEach(() => {
  localStorage.clear();
  useAuthStore.setState({
    user: null,
    token: null,
    isAuthenticated: false,
    isLoading: false,
    error: null,
  });
  useUIStore.setState({ signupPrompt: null });
});

afterEach(() => {
  vi.restoreAllMocks();
});

describe("Try the demo", () => {
  it("starts a guest session and opens the dashboard", async () => {
    const start = vi.spyOn(authService, "startGuest").mockResolvedValue({
      access_token: "guest-access",
      refresh_token: "guest-refresh",
      token_type: "bearer",
      user: guest,
    });
    renderWithRoutes(<DemoCallout />, "/login");

    fireEvent.click(screen.getByRole("button", { name: /try the demo/i }));

    expect(await screen.findByText("Dashboard page")).toBeInTheDocument();
    expect(start).toHaveBeenCalledTimes(1);
    expect(ls.getToken()).toBe("guest-access");
    expect(useAuthStore.getState().user?.is_guest).toBe(true);
  });

  it("shows the friendly message when the demo is full for today", async () => {
    vi.spyOn(authService, "startGuest").mockRejectedValue(
      new AxiosError("HTTP 429", "ERR_BAD_REQUEST", undefined, null, {
        status: 429,
        data: {
          detail: {
            code: "guest_cap",
            message: "The demo is busy today. Please sign up instead — it's free.",
          },
        },
      } as AxiosResponse)
    );
    renderWithRoutes(<DemoCallout />, "/login");

    fireEvent.click(screen.getByRole("button", { name: /try the demo/i }));

    expect(await screen.findByRole("alert")).toHaveTextContent("The demo is busy today.");
    expect(screen.queryByText("Dashboard page")).not.toBeInTheDocument();
    expect(useAuthStore.getState().isAuthenticated).toBe(false);
  });

  it("reuses the current guest session instead of creating another account", async () => {
    signIn(guest);
    const start = vi.spyOn(authService, "startGuest");
    renderWithRoutes(<DemoCallout />, "/login");

    fireEvent.click(screen.getByRole("button", { name: /try the demo/i }));

    expect(await screen.findByText("Dashboard page")).toBeInTheDocument();
    expect(start).not.toHaveBeenCalled();
  });
});

describe("GuestBanner", () => {
  it("is shown to guests, without their placeholder email", () => {
    signIn(guest);
    renderWithRoutes(<GuestBanner />);

    expect(screen.getByText(/You're exploring the demo/)).toHaveTextContent(
      "1 playlist import (up to 15 videos), 1 AI summary, 1 AI quiz, 3 AI tutor questions and 1 course recommendation are on us."
    );
    expect(screen.queryByText(/guest\.youto\.invalid/)).not.toBeInTheDocument();
  });

  it("is hidden for members and signed-out visitors", () => {
    const { unmount } = renderWithRoutes(<GuestBanner />);
    expect(screen.queryByText(/exploring the demo/)).not.toBeInTheDocument();
    unmount();

    signIn(member);
    renderWithRoutes(<GuestBanner />);
    expect(screen.queryByText(/exploring the demo/)).not.toBeInTheDocument();
  });

  it("'Sign up free' ends the demo session and opens sign-up", async () => {
    signIn(guest);
    const logout = vi.spyOn(authService, "logout").mockResolvedValue(undefined);
    renderWithRoutes(<GuestBanner />);

    fireEvent.click(screen.getByRole("button", { name: "Sign up free" }));

    expect(await screen.findByText("Signup page")).toBeInTheDocument();
    await waitFor(() => expect(logout).toHaveBeenCalledWith("refresh-1"));
    expect(useAuthStore.getState().isAuthenticated).toBe(false);
    expect(ls.getToken()).toBeNull();
    // Signing out must not let the protected page's guard redirect to /login instead.
    expect(screen.getByText("Signup page")).toBeInTheDocument();
    expect(screen.queryByText("Login page")).not.toBeInTheDocument();
  });

  it("visiting /signup normally keeps a guest's demo session", async () => {
    signIn(guest);
    const logout = vi.spyOn(authService, "logout").mockResolvedValue(undefined);
    renderWithRoutes(<GuestBanner />, "/signup");

    expect(await screen.findByText("Signup page")).toBeInTheDocument();
    expect(logout).not.toHaveBeenCalled();
    expect(useAuthStore.getState().isAuthenticated).toBe(true);
  });
});

describe("SignupPromptModal", () => {
  it.each([
    ["import", "That was your free playlist import"],
    ["summary", "That was your free AI summary"],
    ["recommendation", "That was your free recommendation"],
    ["quiz", "That was your free AI quiz"],
    [undefined, "You've reached the demo limit"],
  ])("shows the headline for feature %s", (feature, headline) => {
    renderWithRoutes(<SignupPromptModal />);
    act(() => useUIStore.getState().openSignupPrompt(feature));

    const dialog = screen.getByRole("dialog");
    expect(dialog).toHaveAccessibleName(headline);
    expect(dialog).toHaveTextContent("Create a free account to keep going");
  });

  it("closes with 'Not now' and with Escape", () => {
    renderWithRoutes(<SignupPromptModal />);
    act(() => useUIStore.getState().openSignupPrompt("import"));

    fireEvent.click(screen.getByRole("button", { name: "Not now" }));
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(useUIStore.getState().signupPrompt).toBeNull();

    act(() => useUIStore.getState().openSignupPrompt("import"));
    fireEvent.keyDown(screen.getByRole("dialog"), { key: "Escape" });
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("'Log in' signs the guest out and opens the login page", async () => {
    signIn(guest);
    const logout = vi.spyOn(authService, "logout").mockResolvedValue(undefined);
    renderWithRoutes(<SignupPromptModal />);
    act(() => useUIStore.getState().openSignupPrompt("summary"));

    fireEvent.click(screen.getByRole("button", { name: "Log in" }));

    expect(await screen.findByText("Login page")).toBeInTheDocument();
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    await waitFor(() => expect(logout).toHaveBeenCalledWith("refresh-1"));
    expect(useAuthStore.getState().isAuthenticated).toBe(false);
  });
});
