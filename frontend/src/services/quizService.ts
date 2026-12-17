import api from "./api";
import type { LessonQuiz } from "../types";

export const quizService = {
  /** The lesson's saved quiz (or null) and whether one can be generated. */
  getQuiz: async (lessonId: number): Promise<LessonQuiz> => {
    const { data } = await api.get<LessonQuiz>(`/api/lessons/${lessonId}/quiz`);
    return data;
  },

  /** Returns the saved quiz, or has Gemini write one; `regenerate` replaces the saved one. */
  generateQuiz: async (lessonId: number, regenerate = false): Promise<LessonQuiz> => {
    const { data } = await api.post<LessonQuiz>(`/api/lessons/${lessonId}/quiz`, { regenerate });
    return data;
  },
};
