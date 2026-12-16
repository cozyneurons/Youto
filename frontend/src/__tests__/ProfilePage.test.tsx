import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import ProfilePage from "../pages/ProfilePage";
import { authService } from "../services/authService";
import { useAuthStore } from "../store/authStore";
import { redirectToLogin } from "../utils/navigation";

vi.mock("../utils/navigation", () => ({ redirectToLogin: vi.fn() }));
vi.mock("../services/api", () => ({
  default: {
    get: vi.fn().mockResolvedValue({
      data: { heatmap: {}, current_streak: 0, longest_streak: 0 },
    }),
    put: vi.fn(),
    post: vi.fn(),
  },
}));

describe("ProfilePage sign out", () => {
  beforeEach(() => {
    vi.mocked(redirectToLogin).mockClear();
    useAuthStore.setState({
      user: { id: 1, email: "a@b.c", name: "A", avatar_url: null, created_at: null },
      token: "access-abc",
      isAuthenticated: false,
    });
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("leaves the page only after the revocation request settles", async () => {
    let finish: () => void = () => {};
    vi.spyOn(authService, "logout").mockReturnValue(
      new Promise<void>((resolve) => {
        finish = resolve;
      })
    );
    render(
      <MemoryRouter>
        <ProfilePage />
      </MemoryRouter>
    );

    fireEvent.click(screen.getByRole("button", { name: "Sign out" }));
    await act(async () => {});
    expect(redirectToLogin).not.toHaveBeenCalled();

    finish();
    await waitFor(() => expect(redirectToLogin).toHaveBeenCalledTimes(1));
  });
});
