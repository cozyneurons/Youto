import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { progressService } from "../services/progressService";
import { useProgressStore } from "../store/progressStore";

describe("useProgressStore", () => {
  beforeEach(() => {
    useProgressStore.setState({ completedLessons: {}, courseProgress: null, isLoading: false });
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("loads completed lessons from the server", async () => {
    vi.spyOn(progressService, "getCourseProgress").mockResolvedValue({
      completed: 1,
      total: 3,
      percentage: 33.3,
      completed_lesson_ids: [11],
    });

    await useProgressStore.getState().fetchProgress(1, 5);

    const state = useProgressStore.getState();
    expect(state.completedLessons[11]).toBe(true);
    expect(state.completedLessons[12]).toBeFalsy();
    expect(state.courseProgress?.completed).toBe(1);
  });

  it("keeps known completions when an older backend omits the ids", async () => {
    useProgressStore.setState({ completedLessons: { 11: true } });
    vi.spyOn(progressService, "getCourseProgress").mockResolvedValue({
      completed: 1,
      total: 3,
      percentage: 33.3,
    });

    await useProgressStore.getState().fetchProgress(1, 5);

    expect(useProgressStore.getState().completedLessons[11]).toBe(true);
  });

  it("ignores a slow response for a course the user already left", async () => {
    let resolveA: (v: { completed: number; total: number; percentage: number }) => void = () => {};
    vi.spyOn(progressService, "getCourseProgress")
      .mockImplementationOnce(() => new Promise((r) => (resolveA = r)))
      .mockResolvedValueOnce({ completed: 0, total: 2, percentage: 0, completed_lesson_ids: [] });

    const a = useProgressStore.getState().fetchProgress(1, 1);
    await useProgressStore.getState().fetchProgress(1, 2);
    resolveA({ completed: 4, total: 4, percentage: 100 });
    await a;

    expect(useProgressStore.getState().courseProgress?.total).toBe(2);
  });

  it("counts a double-clicked completion once", async () => {
    useProgressStore.setState({
      courseProgress: { completed: 0, total: 3, percentage: 0 },
    });
    const mark = vi.spyOn(progressService, "markComplete").mockResolvedValue({ completed: true });

    await Promise.all([
      useProgressStore.getState().markComplete(11),
      useProgressStore.getState().markComplete(11),
    ]);
    await useProgressStore.getState().markComplete(11);

    expect(mark).toHaveBeenCalledTimes(1);
    expect(useProgressStore.getState().courseProgress).toMatchObject({
      completed: 1,
      percentage: 33.3,
    });
  });

  it("does not count a lesson the server already reported as complete", async () => {
    vi.spyOn(progressService, "getCourseProgress").mockResolvedValue({
      completed: 1,
      total: 1,
      percentage: 100,
      completed_lesson_ids: [11],
    });
    const mark = vi.spyOn(progressService, "markComplete").mockResolvedValue({ completed: true });

    await useProgressStore.getState().fetchProgress(1, 5);
    await useProgressStore.getState().markComplete(11);

    expect(mark).not.toHaveBeenCalled();
    expect(useProgressStore.getState().courseProgress?.completed).toBe(1);
  });
});
