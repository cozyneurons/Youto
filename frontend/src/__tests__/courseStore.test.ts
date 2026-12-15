import { AxiosError, type AxiosResponse } from "axios";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { courseService } from "../services/courseService";
import { COURSE_NOT_FOUND_MESSAGE, useCourseStore } from "../store/courseStore";
import type { Course } from "../types";

const course = (id: number, title = `Course ${id}`): Course => ({
  id,
  title,
  description: null,
  youtube_url: null,
  thumbnail_url: null,
  total_duration: null,
  deadline: null,
  created_by: 1,
  created_at: null,
  import_status: "ready",
  lessons: [],
});

const notFound = () =>
  new AxiosError("Not found", "ERR_BAD_REQUEST", undefined, null, {
    status: 404,
    data: { detail: "Course not found" },
  } as AxiosResponse);

describe("courseStore.fetchCourse", () => {
  beforeEach(() => {
    useCourseStore.setState({ currentCourse: null, lessons: [], isLoading: false, error: null });
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("drops the previous course when the next one fails to load", async () => {
    useCourseStore.setState({ currentCourse: course(1), lessons: [] });
    vi.spyOn(courseService, "getCourse").mockRejectedValue(notFound());

    await useCourseStore.getState().fetchCourse(99);

    const state = useCourseStore.getState();
    expect(state.currentCourse).toBeNull();
    expect(state.error).toBe(COURSE_NOT_FOUND_MESSAGE);
    expect(state.isLoading).toBe(false);
  });

  it("ignores a slow response for a course the user already left", async () => {
    let resolveA: (c: Course) => void = () => {};
    vi.spyOn(courseService, "getCourse")
      .mockImplementationOnce(() => new Promise((r) => (resolveA = r)))
      .mockResolvedValueOnce(course(2));

    const a = useCourseStore.getState().fetchCourse(1);
    await useCourseStore.getState().fetchCourse(2);
    resolveA(course(1));
    await a;

    expect(useCourseStore.getState().currentCourse?.id).toBe(2);
  });
});
