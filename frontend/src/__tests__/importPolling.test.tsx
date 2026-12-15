import { act, fireEvent, render } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import DiscoverPage from "../pages/DiscoverPage";
import UploadPage from "../pages/UploadPage";
import api from "../services/api";
import { IMPORT_POLL_INTERVAL_MS } from "../services/uploadService";
import { useAuthStore } from "../store/authStore";

vi.mock("../services/api", () => ({
  default: { get: vi.fn(), post: vi.fn(), put: vi.fn() },
}));

const PLAYLIST_URL = "https://www.youtube.com/playlist?list=PL123";

function renderPage(page: React.ReactElement) {
  return render(
    <MemoryRouter initialEntries={["/start"]}>
      <Routes>
        <Route path="/start" element={page} />
        <Route path="/course/:id" element={<p>course page</p>} />
      </Routes>
    </MemoryRouter>
  );
}

describe.each([
  ["UploadPage", () => <UploadPage />],
  ["DiscoverPage", () => <DiscoverPage />],
])("%s import polling", (_name, makePage) => {
  beforeEach(() => {
    vi.useFakeTimers();
    useAuthStore.setState({ user: null, token: null, isAuthenticated: false });
    vi.mocked(api.post).mockResolvedValue({ data: { id: 3, import_status: "processing" } });
    vi.mocked(api.get).mockResolvedValue({ data: { id: 3, import_status: "processing" } });
  });

  afterEach(() => {
    vi.useRealTimers();
    vi.clearAllMocks();
  });

  it("stops polling once the page unmounts", async () => {
    const view = renderPage(makePage());
    const input = view.container.querySelector<HTMLInputElement>("#playlist-url")!;
    fireEvent.change(input, { target: { value: PLAYLIST_URL } });
    fireEvent.submit(input.closest("form")!);

    await act(() => vi.advanceTimersByTimeAsync(IMPORT_POLL_INTERVAL_MS));
    expect(api.post).toHaveBeenCalledTimes(1);
    expect(api.get).toHaveBeenCalledTimes(1);

    view.unmount();
    // The import finishing after the user left must not trigger anything either.
    vi.mocked(api.get).mockResolvedValue({ data: { id: 3, import_status: "ready" } });
    await act(() => vi.advanceTimersByTimeAsync(10_000));

    expect(api.get).toHaveBeenCalledTimes(1);
  });
});
