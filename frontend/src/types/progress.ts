export interface CourseProgress {
  completed: number;
  total: number;
  percentage: number;
  /** Lessons of the course the user completed. Optional: older backends don't send it. */
  completed_lesson_ids?: number[];
}
