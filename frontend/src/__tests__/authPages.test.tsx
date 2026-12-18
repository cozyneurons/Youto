import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { AxiosError, type AxiosResponse } from "axios";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import ForgotPasswordPage from "../pages/ForgotPasswordPage";
import LoginPage from "../pages/LoginPage";
import ResetPasswordPage from "../pages/ResetPasswordPage";
import SignupPage from "../pages/SignupPage";
import VerifyEmailPage from "../pages/VerifyEmailPage";
import { authService } from "../services/authService";
import { useAuthStore } from "../store/authStore";
import { ls } from "../utils/localStorage";

// GoogleAuth needs a GoogleOAuthProvider; the button itself is not under test here.
vi.mock("@react-oauth/google", () => ({ useGoogleLogin: () => vi.fn() }));

const user = {
  id: 1,
  email: "ada@example.com",
  name: "Ada",
  avatar_url: null,
  created_at: null,
  is_guest: false,
};
const tokens = { access_token: "access-1", refresh_token: "refresh-1", token_type: "bearer", user };

const apiError = (status: number, detail: unknown) =>
  new AxiosError(`HTTP ${status}`, "ERR_BAD_REQUEST", undefined, null, {
    status,
    data: { detail },
  } as AxiosResponse);

function renderAt(path: string, element: React.ReactElement, routePath = path.split("?")[0]) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <Routes>
        <Route path={routePath} element={element} />
        <Route path="/dashboard" element={<h1>Dashboard page</h1>} />
        <Route path="/forgot-password" element={<h1>Forgot page</h1>} />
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
});

afterEach(() => {
  vi.restoreAllMocks();
  vi.useRealTimers();
});

describe("LoginPage", () => {
  it("offers Google first, then an 'or' divider, email and password, and the demo", () => {
    renderAt("/login", <LoginPage />);

    const google = screen.getByRole("button", { name: "Continue with Google" });
    const divider = screen.getByText("or");
    const email = screen.getByLabelText("Email");
    expect(google.compareDocumentPosition(divider)).toBe(Node.DOCUMENT_POSITION_FOLLOWING);
    expect(divider.compareDocumentPosition(email)).toBe(Node.DOCUMENT_POSITION_FOLLOWING);
    expect(screen.getByLabelText("Password")).toHaveAttribute("type", "password");
    expect(screen.getByRole("link", { name: "Forgot password?" })).toHaveAttribute(
      "href",
      "/forgot-password"
    );
    expect(screen.getByRole("link", { name: "Create a free account" })).toHaveAttribute(
      "href",
      "/signup"
    );
    expect(screen.getByRole("button", { name: /try the demo/i })).toBeInTheDocument();
  });

  it("logs in and opens the dashboard", async () => {
    const login = vi.spyOn(authService, "login").mockResolvedValue(tokens);
    renderAt("/login", <LoginPage />);

    fireEvent.change(screen.getByLabelText("Email"), { target: { value: " ada@example.com " } });
    fireEvent.change(screen.getByLabelText("Password"), { target: { value: "password123" } });
    fireEvent.click(screen.getByRole("button", { name: "Log in" }));

    expect(await screen.findByText("Dashboard page")).toBeInTheDocument();
    expect(login).toHaveBeenCalledWith("ada@example.com", "password123");
    expect(ls.getToken()).toBe("access-1");
  });

  it("offers to resend the verification email when the address is not verified", async () => {
    vi.spyOn(authService, "login").mockRejectedValue(
      apiError(403, {
        code: "email_not_verified",
        message: "Please verify your email first. We can resend the link.",
      })
    );
    const resend = vi.spyOn(authService, "resendVerification").mockResolvedValue({ message: "ok" });
    renderAt("/login", <LoginPage />);

    fireEvent.change(screen.getByLabelText("Email"), { target: { value: "ada@example.com" } });
    fireEvent.change(screen.getByLabelText("Password"), { target: { value: "password123" } });
    fireEvent.click(screen.getByRole("button", { name: "Log in" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Please verify your email first.");
    fireEvent.click(screen.getByRole("button", { name: "Resend verification email" }));

    expect(await screen.findByText(/Sent! Check your inbox/)).toBeInTheDocument();
    expect(resend).toHaveBeenCalledWith("ada@example.com");
    // The button cools down so the inbox (and the rate limit) is not spammed.
    expect(
      screen.getByRole("button", { name: /Resend verification email \(60s\)/ })
    ).toBeDisabled();
  });

  it("shows a plain error without the resend button for wrong credentials", async () => {
    vi.spyOn(authService, "login").mockRejectedValue(apiError(401, "Invalid email or password"));
    renderAt("/login", <LoginPage />);

    fireEvent.change(screen.getByLabelText("Email"), { target: { value: "ada@example.com" } });
    fireEvent.change(screen.getByLabelText("Password"), { target: { value: "nope-nope" } });
    fireEvent.click(screen.getByRole("button", { name: "Log in" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Invalid email or password");
    expect(screen.queryByRole("button", { name: /resend/i })).not.toBeInTheDocument();
  });
});

describe("SignupPage", () => {
  it("offers Google first, then email sign-up with the password rule", () => {
    renderAt("/signup", <SignupPage />);

    expect(screen.getByRole("button", { name: "Continue with Google" })).toBeInTheDocument();
    expect(screen.getByText("or")).toBeInTheDocument();
    expect(screen.getByLabelText(/Name/)).not.toBeRequired();
    const password = screen.getByLabelText("Password");
    expect(password).toHaveAttribute("minLength", "8");
    expect(password).toHaveAccessibleDescription(/At least 8 characters/);
    expect(screen.getByRole("button", { name: /try the demo/i })).toBeInTheDocument();
  });

  it("replaces the form with a check-your-inbox state and does not sign in", async () => {
    const signup = vi
      .spyOn(authService, "signup")
      .mockResolvedValue({ message: "Check your email to verify your account." });
    renderAt("/signup", <SignupPage />);

    fireEvent.change(screen.getByLabelText(/Name/), { target: { value: "Ada" } });
    fireEvent.change(screen.getByLabelText("Email"), { target: { value: "ada@example.com" } });
    fireEvent.change(screen.getByLabelText("Password"), { target: { value: "password123" } });
    fireEvent.click(screen.getByRole("button", { name: "Create account" }));

    expect(await screen.findByRole("heading", { name: "Check your inbox" })).toBeInTheDocument();
    expect(screen.getByText("ada@example.com")).toBeInTheDocument();
    expect(signup).toHaveBeenCalledWith("ada@example.com", "password123", "Ada");
    expect(screen.queryByLabelText("Password")).not.toBeInTheDocument();
    // An email was just sent, so resending starts on a cooldown.
    expect(
      screen.getByRole("button", { name: /Resend verification email \(60s\)/ })
    ).toBeDisabled();
    expect(useAuthStore.getState().isAuthenticated).toBe(false);
    expect(ls.getToken()).toBeNull();

    fireEvent.click(screen.getByRole("button", { name: "Use a different email" }));
    expect(screen.getByLabelText("Email")).toHaveValue("ada@example.com");
  });

  it("lets the resend button work again after the cooldown", async () => {
    vi.useFakeTimers();
    vi.spyOn(authService, "signup").mockResolvedValue({ message: "ok" });
    const resend = vi.spyOn(authService, "resendVerification").mockResolvedValue({ message: "ok" });
    renderAt("/signup", <SignupPage />);

    fireEvent.change(screen.getByLabelText("Email"), { target: { value: "ada@example.com" } });
    fireEvent.change(screen.getByLabelText("Password"), { target: { value: "password123" } });
    await act(async () => {
      fireEvent.click(screen.getByRole("button", { name: "Create account" }));
    });
    for (let i = 0; i < 60; i++) {
      await act(async () => {
        vi.advanceTimersByTime(1000);
      });
    }

    const button = screen.getByRole("button", { name: "Resend verification email" });
    expect(button).toBeEnabled();
    await act(async () => {
      fireEvent.click(button);
    });
    expect(resend).toHaveBeenCalledWith("ada@example.com");
  });

  it("rejects a short password before calling the API", async () => {
    const signup = vi.spyOn(authService, "signup");
    renderAt("/signup", <SignupPage />);

    fireEvent.change(screen.getByLabelText("Email"), { target: { value: "ada@example.com" } });
    fireEvent.change(screen.getByLabelText("Password"), { target: { value: "short" } });
    fireEvent.submit(screen.getByRole("button", { name: "Create account" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("8 to 128 characters");
    expect(signup).not.toHaveBeenCalled();
  });
});

describe("VerifyEmailPage", () => {
  it("verifies once, signs the user in and opens the dashboard", async () => {
    const verify = vi.spyOn(authService, "verifyEmail").mockResolvedValue(tokens);
    renderAt("/verify-email?token=tok-1", <VerifyEmailPage />);

    expect(await screen.findByRole("heading", { name: "You're in!" })).toBeInTheDocument();
    expect(ls.getToken()).toBe("access-1");
    expect(useAuthStore.getState().isAuthenticated).toBe(true);
    expect(await screen.findByText("Dashboard page", {}, { timeout: 3000 })).toBeInTheDocument();
    expect(verify).toHaveBeenCalledTimes(1);
    expect(verify).toHaveBeenCalledWith("tok-1");
  });

  it("explains an invalid link and offers a new one", async () => {
    vi.spyOn(authService, "verifyEmail").mockRejectedValue(
      apiError(400, { code: "invalid_token", message: "This link is invalid or has expired." })
    );
    const resend = vi.spyOn(authService, "resendVerification").mockResolvedValue({ message: "ok" });
    renderAt("/verify-email?token=bad", <VerifyEmailPage />);

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "This link is invalid or has expired."
    );
    expect(useAuthStore.getState().isAuthenticated).toBe(false);
    const card = screen.getByRole("region", { name: "That link didn't work" });
    expect(within(card).getByRole("link", { name: "Log in" })).toHaveAttribute("href", "/login");

    fireEvent.change(screen.getByLabelText("Email"), { target: { value: "ada@example.com" } });
    fireEvent.click(screen.getByRole("button", { name: "Send a new link" }));
    await waitFor(() => expect(resend).toHaveBeenCalledWith("ada@example.com"));
  });

  it("sends an already verified account to log in instead of offering a new link", async () => {
    vi.spyOn(authService, "verifyEmail").mockRejectedValue(
      apiError(400, {
        code: "already_verified",
        message: "This email is already verified. Please log in.",
      })
    );
    renderAt("/verify-email?token=used", <VerifyEmailPage />);

    const card = await screen.findByRole("region", { name: "Already verified" });
    expect(within(card).getByRole("link", { name: "Log in" })).toHaveAttribute("href", "/login");
    expect(screen.queryByRole("button", { name: "Send a new link" })).not.toBeInTheDocument();
    expect(useAuthStore.getState().isAuthenticated).toBe(false);
  });

  it("does not call the API without a token", () => {
    const verify = vi.spyOn(authService, "verifyEmail");
    renderAt("/verify-email", <VerifyEmailPage />);

    expect(screen.getByRole("alert")).toHaveTextContent("missing its code");
    expect(verify).not.toHaveBeenCalled();
  });
});

describe("ForgotPasswordPage", () => {
  it("always shows the same generic confirmation", async () => {
    const forgot = vi.spyOn(authService, "forgotPassword").mockResolvedValue({ message: "ok" });
    renderAt("/forgot-password", <ForgotPasswordPage />);

    fireEvent.change(screen.getByLabelText("Email"), { target: { value: "ada@example.com" } });
    fireEvent.click(screen.getByRole("button", { name: "Send reset link" }));

    expect(await screen.findByRole("status")).toHaveTextContent(
      "If an account exists for ada@example.com, we've sent a link"
    );
    expect(forgot).toHaveBeenCalledWith("ada@example.com");
  });
});

describe("ResetPasswordPage", () => {
  const fill = (password: string, confirm: string) => {
    fireEvent.change(screen.getByLabelText("New password"), { target: { value: password } });
    fireEvent.change(screen.getByLabelText("Confirm password"), { target: { value: confirm } });
    fireEvent.click(screen.getByRole("button", { name: "Save and log in" }));
  };

  it("checks that both passwords match", async () => {
    const reset = vi.spyOn(authService, "resetPassword");
    renderAt("/reset-password?token=tok-1", <ResetPasswordPage />);

    fill("newpassword1", "newpassword2");

    expect(await screen.findByRole("alert")).toHaveTextContent("don't match");
    expect(reset).not.toHaveBeenCalled();
  });

  it("saves the password, signs in and opens the dashboard", async () => {
    const reset = vi.spyOn(authService, "resetPassword").mockResolvedValue(tokens);
    renderAt("/reset-password?token=tok-1", <ResetPasswordPage />);

    fill("newpassword1", "newpassword1");

    expect(await screen.findByText("Dashboard page")).toBeInTheDocument();
    expect(reset).toHaveBeenCalledWith("tok-1", "newpassword1");
    expect(ls.getToken()).toBe("access-1");
  });

  it("switches to the expired-link state on invalid_token", async () => {
    vi.spyOn(authService, "resetPassword").mockRejectedValue(
      apiError(400, { code: "invalid_token", message: "This link is invalid or has expired." })
    );
    renderAt("/reset-password?token=old", <ResetPasswordPage />);

    fill("newpassword1", "newpassword1");

    expect(await screen.findByRole("heading", { name: "That link didn't work" })).toBeVisible();
    expect(screen.getByRole("link", { name: "Request a new link" })).toHaveAttribute(
      "href",
      "/forgot-password"
    );
    expect(useAuthStore.getState().isAuthenticated).toBe(false);
  });
});
