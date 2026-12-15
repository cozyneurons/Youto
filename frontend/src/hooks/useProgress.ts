import { useEffect } from "react";
import { useProgressStore } from "../store/progressStore";
import { useAuthStore } from "../store/authStore";

export function useProgress(courseId: number) {
  const user = useAuthStore((s) => s.user);
  const { courseProgress, completedLessons, isLoading, fetchProgress, markComplete } =
    useProgressStore();

  const userId = user?.id;

  useEffect(() => {
    if (userId && courseId) fetchProgress(userId, courseId);
  }, [userId, courseId, fetchProgress]);

  return { courseProgress, completedLessons, isLoading, markComplete };
}
