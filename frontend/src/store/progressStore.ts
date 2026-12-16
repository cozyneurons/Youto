import { create } from "zustand";
import type { CourseProgress } from "../types";
import { progressService } from "../services/progressService";

interface ProgressState {
  // keyed by lesson_id
  completedLessons: Record<number, boolean>;
  courseProgress: CourseProgress | null;
  isLoading: boolean;

  fetchProgress: (userId: number, courseId: number) => Promise<void>;
  markComplete: (lessonId: number) => Promise<void>;
  setCompleted: (lessonId: number, value: boolean) => void;
}

// Only the latest fetch may write: a slow response for course A must not overwrite course B,
// and a response that started before a markComplete must not undo it.
let fetchSeq = 0;
// Lessons with a markComplete request in flight, so a double click sends and counts once.
const inFlight = new Set<number>();

export const useProgressStore = create<ProgressState>((set, get) => ({
  completedLessons: {},
  courseProgress: null,
  isLoading: false,

  fetchProgress: async (userId, courseId) => {
    const req = ++fetchSeq;
    set({ isLoading: true });
    try {
      const progress = await progressService.getCourseProgress(userId, courseId);
      if (req !== fetchSeq) return;
      const ids = progress.completed_lesson_ids;
      set((state) => ({
        courseProgress: progress,
        // Older backends don't send the ids; keep what this session knows in that case.
        completedLessons: ids
          ? Object.fromEntries(ids.map((id) => [id, true]))
          : state.completedLessons,
      }));
    } finally {
      if (req === fetchSeq) set({ isLoading: false });
    }
  },

  markComplete: async (lessonId) => {
    if (get().completedLessons[lessonId] || inFlight.has(lessonId)) return;
    inFlight.add(lessonId);
    try {
      await progressService.markComplete(lessonId);
    } finally {
      inFlight.delete(lessonId);
    }
    fetchSeq++;
    set((state) => {
      if (state.completedLessons[lessonId]) return { isLoading: false };
      const cp = state.courseProgress;
      const completed = cp ? Math.min(cp.completed + 1, cp.total) : 0;
      return {
        completedLessons: { ...state.completedLessons, [lessonId]: true },
        isLoading: false,
        courseProgress: cp
          ? {
              ...cp,
              completed,
              percentage: cp.total > 0 ? Math.round((completed / cp.total) * 100 * 10) / 10 : 0,
            }
          : null,
      };
    });
  },

  setCompleted: (lessonId, value) => {
    set((state) => ({
      completedLessons: { ...state.completedLessons, [lessonId]: value },
    }));
  },
}));
