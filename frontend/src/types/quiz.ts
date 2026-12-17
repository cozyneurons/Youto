export interface QuizQuestion {
  question: string;
  /** Always four options. */
  options: string[];
  /** 0-based index of the correct option. */
  answer_index: number;
  /** One sentence on why the correct option is right. */
  explanation: string;
}

export interface Quiz {
  questions: QuizQuestion[];
}

export interface LessonQuiz {
  /** null until a quiz has been generated for the lesson. */
  quiz: Quiz | null;
  /** Whether a quiz can be generated (it is written from the transcript). */
  has_transcript: boolean;
}
