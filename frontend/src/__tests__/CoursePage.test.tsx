import { act, render, screen } from "@testing-library/react";
import { AxiosError, type AxiosResponse } from "axios";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import CoursePage from "../pages/CoursePage";
import { courseService } from "../services/courseService";
import { IMPORT_FAILED_MESSAGE, IMPORT_POLL_INTERVAL_MS } from "../services/uploadService";
import { useAuthStore } from "../store/authStore";
import { useCourseStore } from "../store/courseStore";
import type { Course } from "../types";

const course = (id: number, overrides: Partial<Course> = {}): Course => ({
  id,
  title: `Course ${id}`,
  description: null,
  youtube_url: null,
  thumbnail_url: null,
  total_duration: null,
  deadline: null,
  created_by: 1,
  created_at: null,
  import_status: "ready",
  lessons: [],
  ...overrides,
});

const notFound = () =>
  new AxiosError("Not found", "ERR_BAD_REQUEST", undefined, null, {
    status: 404,
    data: { detail: "Course not found" },
  } as AxiosResponse);

const renderAt = (path: string) =>
  render(
    <MemoryRouter initialEntries={[path]}>
      <Routes>
        <Route path="/course/:id" element={<CoursePage />} />
      </Routes>
    </MemoryRouter>
  );

// Let pending promises (store updates) settle inside act().
const flush = () => act(async () => {});

describe("CoursePage", () => {
  beforeEach(() => {
    // No user: skips friends, WebSocket and progress requests, which these tests don't cover.
    useAuthStore.setState({ user: null, token: null, isAuthenticated: false });
    useCourseStore.setState({ currentCourse: null, lessons: [], isLoading: false, error: null });
  });

  afterEach(() => {
    vi.useRealTimers();
    vi.restoreAllMocks();
  });

  it("shows an error instead of the previously viewed course", async () => {
    useCourseStore.setState({ currentCourse: course(1, { title: "Old course" }) });
    vi.spyOn(courseService, "getCourse").mockRejectedValue(notFound());

    renderAt("/course/99");
    await flush();

    expect(screen.getByText(/Course not found or no longer shared/)).toBeInTheDocument();
    expect(screen.queryByText("Old course")).not.toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Back to Dashboard" })).toBeInTheDocument();
  });

  it("shows not found for a non-numeric course id instead of loading forever", async () => {
    useCourseStore.setState({ currentCourse: course(1, { title: "Old course" }) });

    renderAt("/course/abc");
    await flush();

    expect(screen.getByText("Course not found.")).toBeInTheDocument();
    expect(screen.queryByText("Old course")).not.toBeInTheDocument();
  });

  it("shows import progress and refreshes until the course is ready", async () => {
    vi.useFakeTimers();
    const getCourse = vi
      .spyOn(courseService, "getCourse")
      .mockResolvedValueOnce(course(5, { import_status: "processing" }))
      .mockResolvedValueOnce(course(5, { import_status: "ready" }));

    renderAt("/course/5");
    await flush();
    expect(screen.getByText(/Importing playlist/)).toBeInTheDocument();

    await act(() => vi.advanceTimersByTimeAsync(IMPORT_POLL_INTERVAL_MS));
    expect(getCourse).toHaveBeenCalledTimes(2);
    expect(screen.queryByText(/Importing playlist/)).not.toBeInTheDocument();

    await act(() => vi.advanceTimersByTimeAsync(IMPORT_POLL_INTERVAL_MS * 3));
    expect(getCourse).toHaveBeenCalledTimes(2);
  });

  it("says the import failed when the placeholder course disappears", async () => {
    vi.useFakeTimers();
    vi.spyOn(courseService, "getCourse")
      .mockResolvedValueOnce(course(6, { import_status: "processing" }))
      .mockRejectedValueOnce(notFound());

    renderAt("/course/6");
    await flush();
    await act(() => vi.advanceTimersByTimeAsync(IMPORT_POLL_INTERVAL_MS));

    expect(screen.getByText(IMPORT_FAILED_MESSAGE)).toBeInTheDocument();
  });
});
