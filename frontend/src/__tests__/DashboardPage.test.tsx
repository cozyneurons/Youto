import { act, fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import CourseGrid from "../components/dashboard/CourseGrid";
import DashboardPage from "../pages/DashboardPage";
import { courseService } from "../services/courseService";
import { useAuthStore } from "../store/authStore";
import { useCourseStore } from "../store/courseStore";
import type { Course } from "../types";

const course: Course = {
  id: 7,
  title: "Importing playlist…",
  description: null,
  youtube_url: null,
  thumbnail_url: null,
  total_duration: null,
  deadline: null,
  created_by: 1,
  created_at: null,
  import_status: "processing",
};

describe("DashboardPage", () => {
  beforeEach(() => {
    useAuthStore.setState({ user: null, token: null, isAuthenticated: false });
    useCourseStore.setState({ courses: [], isLoading: false, error: null });
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("shows the load error with a Retry button instead of an empty list", async () => {
    const getCourses = vi
      .spyOn(courseService, "getCourses")
      .mockRejectedValueOnce(new Error("Network Error"))
      .mockResolvedValueOnce([{ ...course, title: "My course", import_status: "ready" }]);

    render(
      <MemoryRouter>
        <DashboardPage />
      </MemoryRouter>
    );
    await act(async () => {});

    expect(screen.getByRole("alert")).toHaveTextContent("Couldn't load your courses");
    expect(screen.queryByText("No courses yet.")).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Retry" }));
    await act(async () => {});

    expect(getCourses).toHaveBeenCalledTimes(2);
    expect(screen.getByText("My course")).toBeInTheDocument();
  });

  it("marks courses whose playlist import is still running", () => {
    render(
      <MemoryRouter>
        <CourseGrid courses={[course]} />
      </MemoryRouter>
    );

    expect(screen.getByText("Importing…")).toBeInTheDocument();
  });
});
