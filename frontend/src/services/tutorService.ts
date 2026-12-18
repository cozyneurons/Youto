import api from "./api";
import type { TutorChat, TutorExchange } from "../types";

export const tutorService = {
  /** The signed-in user's saved chat with the AI tutor about a lesson. */
  getChat: async (lessonId: number): Promise<TutorChat> => {
    const { data } = await api.get<TutorChat>(`/api/lessons/${lessonId}/tutor`);
    return data;
  },

  /** Ask about the lesson's video; `atSeconds` attaches the moment the question is about. */
  ask: async (
    lessonId: number,
    question: string,
    atSeconds: number | null = null
  ): Promise<TutorExchange> => {
    const { data } = await api.post<TutorExchange>(`/api/lessons/${lessonId}/tutor`, {
      question,
      at_seconds: atSeconds,
    });
    return data;
  },

  /** Delete the user's chat about the lesson. */
  clearChat: async (lessonId: number): Promise<void> => {
    await api.delete(`/api/lessons/${lessonId}/tutor`);
  },
};
